"""Generic, permission-checked create/read/update/delete over the registered tables."""

from datetime import date, datetime, time
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import Boolean, Integer, String, Text, cast, func, or_, select
from sqlalchemy.exc import IntegrityError

from app.core.security import now
from app.models import T
from app.repositories.scope import employee_ids, visibility
from app.services import common
from app.services.notify import notify, notify_employee
from app.services.registry import VERIFY_COLUMNS, Resource
from app.services.validation import check_record, column_kind, writable_columns
from app.utils.audit import audit
from app.utils.settings import get_setting
from app.workflows.hooks import RETIREMENT_CHECKS, attendance_metrics

CONFIDENTIAL = {"employee_disciplinary_records", "employee_inquiries", "employee_grievances", "grievance_resolutions",
                "identity_verifications", "employee_salary", "payroll_details"}
HIDDEN = {"account_security", "user_sessions", "users"}


# ---------------------------------------------------------------- labels
def labels_for(db, table_name: str, ids: set) -> dict:
    ids = {i for i in ids if i is not None}
    if not ids:
        return {}
    t = T[table_name]
    if table_name == "employees":
        p = T["persons"]
        rows = db.execute(select(t.c.id, t.c.employee_number, p.c.first_name, p.c.last_name)
                          .join(p, p.c.id == t.c.person_id).where(t.c.id.in_(ids))).all()
        return {r.id: f"{r.first_name} {r.last_name} ({r.employee_number})" for r in rows}
    if table_name == "persons":
        rows = db.execute(select(t.c.id, t.c.first_name, t.c.last_name).where(t.c.id.in_(ids))).all()
        return {r.id: f"{r.first_name} {r.last_name}" for r in rows}
    for name in ("name", "title", "email", "order_number", "case_number", "application_number",
                 "candidate_number", "reference_number", "vacancy_code", "settlement_reference"):
        if name in t.c:
            return dict(db.execute(select(t.c.id, t.c[name]).where(t.c.id.in_(ids))).all())
    return {i: f"#{i}" for i in ids}


def serialize(db, table, rows: list) -> list[dict]:
    result = [dict(r) for r in rows]
    for column in table.columns:
        if column.foreign_keys:
            target = next(iter(column.foreign_keys)).column.table.name
            labels = labels_for(db, target, {r[column.name] for r in result})
            for r in result:
                if r[column.name] is not None:
                    r.setdefault("_labels", {})[column.name] = labels.get(r[column.name], f"#{r[column.name]}")
    if table.name == "employees":
        names = labels_for(db, "persons", {r["person_id"] for r in result})
        for r in result:
            r["full_name"] = names.get(r["person_id"])
    return result


# ---------------------------------------------------------------- reads
def _filter_value(column, raw: str):
    kind = column_kind(column)
    try:
        if kind == "boolean":
            return raw.lower() in ("1", "true", "yes")
        if kind == "integer":
            return int(raw)
        if kind == "number":
            return Decimal(raw)
        if kind == "date":
            return date.fromisoformat(raw)
        return raw
    except (ValueError, ArithmeticError):
        raise HTTPException(422, f"Invalid filter value for {column.name}") from None


def query(db, principal, resource: Resource, *, q=None, filters=None, sort=None, descending=True):
    scope = principal.require(f"{resource.module}.read")
    table = resource.table
    statement = select(table)
    clause = visibility(table, principal, scope)
    if clause is not None:
        statement = statement.where(clause)
    for name, raw in (filters or {}).items():
        column = table.c.get(name)
        if column is None or column_kind(column) in ("json", "datetime", "time") or name.endswith("_hash"):
            continue
        if column.type.__class__.__name__ == "EncryptedText":
            continue
        statement = statement.where(column == _filter_value(column, raw))
    if q:
        term = f"%{q.strip()}%"
        matches = [c.ilike(term) for c in table.columns
                   if isinstance(c.type, (String, Text)) and not c.name.endswith(("_key", "_hash"))]
        e, p = T["employees"], T["persons"]
        people = select(p.c.id).where(or_(p.c.first_name.ilike(term), p.c.last_name.ilike(term),
                                          p.c.first_name.concat(" ").concat(p.c.last_name).ilike(term)))
        staff = select(e.c.id).where(or_(e.c.person_id.in_(people), e.c.employee_number.ilike(term)))
        if "person_id" in table.c:
            matches.append(table.c.person_id.in_(people))
        if "employee_id" in table.c:
            matches.append(table.c.employee_id.in_(staff))
        matches.append(cast(table.c.id, String(20)) == q.strip())
        statement = statement.where(or_(*matches))
    order = table.c.get(sort) if sort else None
    order = table.c.id if order is None else order
    return statement.order_by(order.desc() if descending else order.asc(), table.c.id.desc())


def list_records(db, principal, resource, *, limit=50, offset=0, **options) -> dict:
    statement = query(db, principal, resource, **options)
    total = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery()))
    rows = db.execute(statement.limit(limit).offset(offset)).mappings().all()
    if resource.name in CONFIDENTIAL:
        audit(db, principal, "view", resource.name)
        db.commit()
    return {"total": total, "items": serialize(db, resource.table, rows)}


def get_record(db, principal, resource, record_id: int, permission: str = "read") -> dict:
    """The row, or 404 when it does not exist or is outside the principal's scope."""
    scope = principal.require(f"{resource.module}.{permission}")
    table = resource.table
    statement = select(table).where(table.c.id == record_id)
    clause = visibility(table, principal, scope)
    if clause is not None:
        statement = statement.where(clause)
    found = db.execute(statement).mappings().first()
    if found is None:
        raise HTTPException(404, f"{resource.label} record not found")
    return dict(found)


# ---------------------------------------------------------------- writes
def _is_own(db, principal, resource, record: dict) -> bool:
    if not principal.employee:
        return False
    if resource.name == "employees":
        return record.get("id") == principal.employee_id
    if resource.name == "persons":
        return record.get("id") == principal.employee.person_id
    return (record.get("employee_id") == principal.employee_id
            or ("person_id" in record and record["person_id"] == principal.employee.person_id))


def _check_scope(db, principal, resource, record: dict, scope: str):
    """A new or changed row must stay inside the writer's scope."""
    ids = employee_ids(principal, scope)
    if ids is None:
        return
    allowed = set(db.scalars(ids))
    if record.get("employee_id") and record["employee_id"] not in allowed:
        raise HTTPException(403, "That employee is outside your access")
    if record.get("person_id"):
        e = T["employees"]
        if not allowed & set(db.scalars(select(e.c.id).where(e.c.person_id == record["person_id"]))):
            raise HTTPException(403, "That person is outside your access")


def _check_verification(db, principal, resource, changes: dict, record: dict):
    touched = [c for c in VERIFY_COLUMNS if c in changes and changes[c] not in (None, False, "pending")]
    if touched:
        principal.require(f"{resource.module}.verify")
        if _is_own(db, principal, resource, record):
            raise HTTPException(403, "You cannot verify your own record")


def _prepare(db, principal, resource, record: dict, changes: dict, existing: dict | None) -> None:
    """Derived values and business rules applied before saving. Mutates `changes`."""
    name, table, new = resource.name, resource.table, existing is None
    if name == "persons" and not record.get("full_legal_name"):
        changes["full_legal_name"] = " ".join(filter(None, [record.get("first_name"), record.get("middle_name"), record.get("last_name")]))
    if name == "employees":
        if record.get("designation_id") and (new or "designation_id" in changes):
            changes["designation"] = common.row(db, "designations", record["designation_id"])["name"]
        if "employment_status" in changes:
            changes["is_active"] = changes["employment_status"] not in ("retired", "resigned", "separated", "deceased")
            if existing and not changes["is_active"]:
                principal.require("employees.archive")
    if name == "employee_attendance":
        changes.update(attendance_metrics(db, record.get("check_in"), record.get("check_out")))
    if name == "attendance_corrections" and not (record.get("requested_check_in") or record.get("requested_check_out")):
        raise HTTPException(422, "Give the corrected check-in or check-out time")
    if name == "leave_applications":
        start, end = record["start_date"], record["end_date"]
        if end >= start:
            employee = common.row(db, "employees", record["employee_id"])
            changes["days_requested"] = len(common.working_days(db, start, end, employee["campus_id"], get_setting(db, "weekly_off_days")))
    if name == "employee_duty_assignments":
        if new:
            changes["assigned_by_user_id"] = principal.id
        if record.get("status") == "completed":
            changes["completion_percent"] = 100
            changes["completed_at"] = record.get("completed_at") or common.today()
    if name == "recruitment_candidates" and new and not record.get("candidate_number"):
        changes["candidate_number"] = common.reference("CAN")
    if name == "job_applications" and new:
        vacancy = common.row(db, "vacancies", record["vacancy_id"], "Vacancy")
        notice = common.row(db, "recruitment_notifications", vacancy["notification_id"], "Notification")
        if vacancy["status"] != "open" or not notice["opens_at"] <= common.today() <= notice["closes_at"]:
            raise HTTPException(409, "This vacancy is not accepting applications")
        changes["submitted_at"] = now()
    if name == "job_applications" and changes.get("status") == "shortlisted":
        changes["shortlisted_at"] = now()
    if name == "vacancies" and changes.get("status") == "open":
        notice = common.row(db, "recruitment_notifications", record["notification_id"], "Notification")
        if notice["status"] != "published":
            raise HTTPException(409, "Publish the recruitment notification before opening the vacancy")
    if name == "employee_grievances" and new:
        changes.update(reference_number=common.reference("GRV"), submitted_at=now(), status="submitted")
        changes.pop("assigned_to_user_id", None)
    if name == "grievance_resolutions" and new:
        changes.update(resolved_by_user_id=principal.id, resolved_at=record.get("resolved_at") or now())
        common.update(db, "employee_grievances", record["grievance_id"], status="resolved")
    if name == "identity_verifications" and changes.get("verification_status") == "verified":
        changes.update(verified_by_user_id=principal.id, verified_at=now())
    if name == "probation_records" and new:
        changes.setdefault("status", "draft")
    if name == "delegation_of_powers" and new:
        if record["delegate_user_id"] == principal.id:
            raise HTTPException(422, "You cannot delegate to yourself")
        code = record.get("permission_code")
        if code and not principal.can(code):
            raise HTTPException(403, "You can only delegate permissions you hold")
        changes["grantor_user_id"] = principal.id
    if name == "transfer_requests" and new:
        changes["requested_by_user_id"] = principal.id
    if name == "employee_appraisals" and new:
        changes["reviewer_user_id"] = principal.id
    if name == "overtime_records" and changes.get("status") == "approved" and not record.get("approved_amount"):
        changes["approved_amount"] = common.money(record["hours"]) * common.money(get_setting(db, "overtime_hourly_rate"))


def _after(db, principal, resource, record: dict, existing: dict | None):
    name = resource.name
    if existing is None:
        if name == "employees":
            common.history(db, record["id"], "joining", record.get("joining_date") or common.today(), record["employee_number"])
        if name == "employee_duty_assignments":
            notify_employee(db, record["employee_id"], "New duty assigned", f"Due {record.get('due_date') or 'no date set'}.")
        if name == "interview_records":
            application = common.row(db, "job_applications", record["application_id"])
            notify(db, principal.id, "Interview scheduled", f"{application['application_number']} at {record['scheduled_at']}")
            common.update(db, "job_applications", application["id"], status="interviewed" if record.get("score") is not None else application["status"])
        if name == "training_programs":
            users = T["users"]
            for user_id in db.scalars(select(users.c.id).where(users.c.employee_id.is_not(None), users.c.is_active.is_(True))):
                notify(db, user_id, "Training opportunity", record["title"], f"training:{record['id']}")


def _save_error(exc: IntegrityError):
    message = str(exc.orig).lower()
    if "unique" in message or "duplicate" in message:
        return HTTPException(409, "A record with the same unique value already exists")
    return HTTPException(409, "The record refers to something that does not exist, or is still in use")


def create_record(db, principal, resource: Resource, data: dict) -> dict:
    if resource.readonly:
        raise HTTPException(405, "These records are created by the system")
    scope = principal.require(f"{resource.module}.create")
    table = resource.table
    if scope == "self":
        if not resource.self_create or not principal.employee:
            raise HTTPException(403, "Your account cannot create this record")
        if "employee_id" in table.c:
            data["employee_id"] = principal.employee_id
        if "person_id" in table.c:
            data["person_id"] = principal.employee.person_id
    changes = {k: v for k, v in data.items() if v is not None}
    if resource.workflow:
        changes["status"] = "draft"
    record = {c.name: changes.get(c.name, c.default.arg if c.default is not None and c.default.is_scalar else None) for c in table.columns}
    _check_scope(db, principal, resource, changes, scope)
    _check_verification(db, principal, resource, changes, record)
    if scope != "self" and not resource.self_create and resource.name != "persons" and _is_own(db, principal, resource, record):
        raise HTTPException(403, "You cannot create official records about yourself")
    try:
        _prepare(db, principal, resource, record, changes, None)
        record.update(changes)
        check_record(db, resource, record, None)
        record_id = db.execute(table.insert().values(**changes)).inserted_primary_key[0]
        record["id"] = record_id
        _after(db, principal, resource, record, None)
        audit(db, principal, "create", resource.name, record_id)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _save_error(exc) from exc
    return serialize(db, table, [common.row(db, resource.name, record_id)])[0]


def update_record(db, principal, resource: Resource, record_id: int, changes: dict) -> dict:
    if resource.readonly:
        raise HTTPException(405, "These records are maintained by the system")
    scope = principal.require(f"{resource.module}.update")
    table = resource.table
    existing = get_record(db, principal, resource, record_id, "update")
    own = _is_own(db, principal, resource, existing)
    if scope == "self":
        if not own or not set(changes) <= resource.self_update:
            raise HTTPException(403, "You may only change permitted fields on your own records. Use a profile correction request for verified records")
        if "status" in changes and resource.name == "employee_duty_assignments" and changes["status"] not in ("in_progress", "completed", "rejected"):
            raise HTTPException(403, "You can mark a duty in progress, completed or rejected")
    elif own and not set(changes) <= resource.self_update:
        raise HTTPException(403, "Someone else must change your official records")
    # Retirement verification happens while the case is in the approval chain.
    verifying = (resource.name == "retirement_cases" and existing.get("status") == "pending"
                 and set(changes) <= set(RETIREMENT_CHECKS))
    if verifying:
        principal.require("retirement.verify")
    elif resource.workflow and existing.get("status") not in ("draft", "rejected"):
        raise HTTPException(409, "Submitted or approved records cannot be edited")
    if resource.name in ("employee_allowances", "employee_deductions") and "amount" in changes and existing["effective_from"] <= common.today():
        raise HTTPException(409, "Active amounts are history: set an end date and add a new entry")
    record = {**existing, **changes}
    _check_scope(db, principal, resource, {k: v for k, v in changes.items() if k in ("employee_id", "person_id")}, scope)
    _check_verification(db, principal, resource, changes, existing)
    # Editing a verified record sends it back for verification.
    if "verification_status" in existing and existing["verification_status"] == "verified" and "verification_status" not in changes:
        changes["verification_status"] = "pending"
    if not changes:
        return serialize(db, table, [existing])[0]
    try:
        _prepare(db, principal, resource, record, changes, existing)
        record.update(changes)
        check_record(db, resource, record, record_id)
        db.execute(table.update().where(table.c.id == record_id).values(**changes))
        before = {k: existing.get(k) for k in changes if table.c[k].type.__class__.__name__ != "EncryptedText"}
        audit(db, principal, "update", resource.name, record_id, {"previous": before})
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _save_error(exc) from exc
    return serialize(db, table, [common.row(db, resource.name, record_id)])[0]


def delete_record(db, principal, resource: Resource, record_id: int) -> None:
    if not resource.deletable:
        raise HTTPException(405, "Official records are kept: change their status instead")
    principal.require(f"{resource.module}.delete" if principal.scope(f"{resource.module}.delete") else f"{resource.module}.update")
    permission = "delete" if principal.can(f"{resource.module}.delete") else "update"
    existing = get_record(db, principal, resource, record_id, permission)
    own = _is_own(db, principal, resource, existing)
    if principal.scope(f"{resource.module}.{permission}") == "self" and not (own and resource.self_update):
        raise HTTPException(403, "You cannot delete this record")
    if resource.workflow and existing.get("status") != "draft":
        raise HTTPException(409, "Only drafts can be deleted")
    try:
        db.execute(resource.table.delete().where(resource.table.c.id == record_id))
        audit(db, principal, "delete", resource.name, record_id)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _save_error(exc) from exc

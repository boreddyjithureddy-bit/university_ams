"""Operations that are more than create/read/update: payroll, eligibility, joining, imports, self-service."""

import csv
import io
from calendar import month_name
from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from pydantic import BaseModel, ConfigDict, EmailStr, Field, ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import Principal, get_principal, require
from app.core.security import now
from app.db.session import get_db
from app.models import T
from app.reports import render
from app.reports import definitions as reports
from app.repositories.scope import employee_ids, visibility
from app.services import lifecycle, payroll, records
from app.services.accounts import check_assignable, create_user
from app.services.common import add_months, history, insert, money, reference, row, today, update
from app.services.records import labels_for, serialize
from app.services.registry import RESOURCES, STATUS_CHOICES, choices
from app.services.validation import column_kind, input_model, writable_columns
from app.utils.audit import audit
from app.utils.settings import DEFAULTS, get_setting
from app.workflows import engine, hooks

router = APIRouter(prefix="/api")


def _visible(db, principal, name: str, record_id: int, permission: str = "read") -> dict:
    return records.get_record(db, principal, RESOURCES[name], record_id, permission)


# ---------------------------------------------------------------- interface metadata
@router.get("/meta", tags=["System"])
def meta(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    """Field definitions and allowed actions for every record type, used to build the forms."""
    result = {}
    for resource in RESOURCES.values():
        workflow_access = resource.workflow and any(principal.can(c) for c in ("approve.hod", "approve.dean", "approve.hr", "approve.finance", "approve.committee", "approve.authority", "approve.reporting"))
        if not principal.can(f"{resource.module}.read") and not workflow_access:
            continue
        create_scope = principal.scope(f"{resource.module}.create")
        update_scope = principal.scope(f"{resource.module}.update")
        can_create = not resource.readonly and create_scope is not None and (create_scope != "self" or resource.self_create)
        can_update = not resource.readonly and update_scope is not None and (update_scope != "self" or bool(resource.self_update))
        writable = {c.name for c in writable_columns(resource)}
        fields = []
        for column in resource.table.columns:
            if column.name in ("id", "created_at", "updated_at") or column.name.endswith(("_key", "_hash")):
                continue
            target = next(iter(column.foreign_keys)).column.table.name if column.foreign_keys else None
            fields.append({
                "name": column.name, "label": reports.title_of(column.name), "kind": column_kind(column),
                "required": not column.nullable and column.default is None, "options": choices(resource.name, column.name),
                "ref": target, "writable": column.name in writable,
                "self_writable": column.name in resource.self_update})
        result[resource.name] = {
            "label": resource.label, "module": resource.module, "workflow": resource.workflow,
            "create": can_create, "update": can_update, "self_only": create_scope == "self" or update_scope == "self",
            "delete": resource.deletable and (principal.can(f"{resource.module}.delete") or principal.can(f"{resource.module}.update")),
            "export": principal.can("reports.export"), "fields": fields}
    return result


@router.get("/lookup/{table}", tags=["System"])
def lookup(table: str, q: str = "", principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    """Id/name pairs for dropdowns. Only reference data and records in the caller's scope."""
    if table == "users":
        if not (principal.can("permissions.read") or principal.can("duties.assign")):
            return []
        u = T["users"]
        return [{"id": r.id, "label": r.email} for r in db.execute(select(u.c.id, u.c.email).where(u.c.email.ilike(f"%{q}%")).limit(500))]
    if table not in RESOURCES:
        raise HTTPException(404, "Unknown list")
    resource = RESOURCES[table]
    if table == "persons" or principal.can(f"{resource.module}.read"):
        if not principal.can(f"{resource.module}.read"):
            return []
        statement = records.query(db, principal, resource, q=q or None, descending=False)
        ids = [r["id"] for r in db.execute(statement.limit(500)).mappings()]
    elif table in ("departments", "campuses", "designations", "leave_types", "faculties", "schools", "offices"):
        ids = list(db.scalars(select(resource.table.c.id).limit(500)))
    else:
        return []
    names = labels_for(db, table, set(ids))
    return [{"id": i, "label": names.get(i, f"#{i}")} for i in ids]


# ---------------------------------------------------------------- employee registration and import
class Registration(BaseModel):
    model_config = ConfigDict(extra="forbid")
    person: dict
    employee: dict
    login_email: EmailStr | None = None
    login_password: str | None = None
    role: str = "Employee Self-Service"


def _register(db, principal, person: dict, employee: dict) -> int:
    """Validate and insert a person and their employee record in one transaction."""
    person_data = input_model(RESOURCES["persons"], False)(**person).model_dump(exclude_unset=True, exclude_none=True)
    person_data["full_legal_name"] = person_data.get("full_legal_name") or " ".join(
        filter(None, [person_data.get(k) for k in ("first_name", "middle_name", "last_name")]))
    if person_data.get("date_of_birth") and person_data["date_of_birth"] >= today():
        raise HTTPException(422, "Date of birth must be in the past")
    person_id = insert(db, "persons", **person_data)
    data = input_model(RESOURCES["employees"], False)(**{**employee, "person_id": person_id}).model_dump(exclude_unset=True, exclude_none=True)
    if data.get("designation_id"):
        data["designation"] = row(db, "designations", data["designation_id"])["name"]
    employee_id = insert(db, "employees", **data)
    history(db, employee_id, "joining", data.get("joining_date") or today(), data["employee_number"])
    audit(db, principal, "create", "employees", employee_id)
    for user_id in engine.users_with(db, "approve.hr"):
        engine.notify(db, user_id, "New employee registration", f"{data['employee_number']} was registered.", f"new:{employee_id}")
    return employee_id


@router.post("/employees/register", status_code=201, tags=["Employees"])
def register(payload: Registration, principal: Principal = Depends(require("employees.create")), db: Session = Depends(get_db)):
    """New employee with personal record and, optionally, a portal login."""
    if principal.scope("employees.create") != "all":
        data_department = payload.employee.get("department_id")
        if not data_department or data_department != principal.department_id:
            raise HTTPException(403, "You can only register employees in your own department")
    try:
        employee_id = _register(db, principal, payload.person, payload.employee)
        if payload.login_email:
            principal.require("permissions.create")
            check_assignable(principal, db, [payload.role])
            create_user(db, payload.login_email, payload.login_password or "", [payload.role], employee_id)
        db.commit()
    except ValidationError as exc:
        db.rollback()
        raise HTTPException(422, "; ".join(f"{e['loc'][-1]}: {e['msg']}" for e in exc.errors())) from None
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Employee number or email is already in use") from None
    return {"id": employee_id}


@router.post("/employees/import", tags=["Employees"])
def bulk_import(file: UploadFile = File(...), principal: Principal = Depends(require("employees.create")), db: Session = Depends(get_db)):
    """CSV with person and employee column names. Either every row imports or none do."""
    if principal.scope("employees.create") != "all":
        raise HTTPException(403, "Bulk import needs university-wide access")
    try:
        text = file.file.read(5_000_000).decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(422, "Save the file as UTF-8 CSV") from None
    person_fields = set(T["persons"].columns.keys())
    created, errors = 0, []
    for number, line in enumerate(csv.DictReader(io.StringIO(text)), start=2):
        values = {k.strip(): v.strip() for k, v in line.items() if k and v and v.strip()}
        savepoint = db.begin_nested()
        try:
            _register(db, principal, {k: v for k, v in values.items() if k in person_fields},
                      {k: v for k, v in values.items() if k not in person_fields})
            savepoint.commit()
            created += 1
        except ValidationError as exc:
            savepoint.rollback()
            errors.append({"row": number, "error": "; ".join(f"{e['loc'][-1]}: {e['msg']}" for e in exc.errors())})
        except (IntegrityError, HTTPException) as exc:
            savepoint.rollback()
            errors.append({"row": number, "error": getattr(exc, "detail", "duplicate or invalid value")})
    if errors or not created:
        db.rollback()
        return {"imported": 0, "errors": errors or [{"row": 1, "error": "No rows found"}]}
    db.commit()
    return {"imported": created, "errors": []}


@router.get("/employees/{employee_id}/profile", tags=["Employees"])
def profile(employee_id: int, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    """Everything about one employee that the caller is allowed to see."""
    employee = _visible(db, principal, "employees", employee_id)
    p = T["persons"]
    own = employee_id == principal.employee_id
    result = {"employee": serialize(db, T["employees"], [employee])[0], "sections": {}}
    if own or principal.scope("persons.read") == "all":
        result["person"] = dict(db.execute(select(p).where(p.c.id == employee["person_id"])).mappings().first())
    sections = ("person_addresses person_contacts emergency_contacts employee_dependents employee_nominees identity_verifications "
                "document_registry employee_qualifications employee_experience employee_certifications employee_skills "
                "employee_publications employee_awards employee_projects employee_memberships employee_service_history "
                "designation_history employee_duty_assignments employee_attendance employee_leave_balances leave_applications "
                "employee_salary salary_revisions salary_slips increment_proposals promotion_orders transfer_orders "
                "employee_training employee_appraisals probation_records employment_contracts retirement_eligibility").split()
    for name in sections:
        resource = RESOURCES[name]
        scope = principal.scope(f"{resource.module}.read")
        if not scope:
            continue
        table = resource.table
        statement = select(table)
        clause = visibility(table, principal, scope)
        if clause is not None:
            statement = statement.where(clause)
        key = table.c.person_id == employee["person_id"] if "employee_id" not in table.c else table.c.employee_id == employee_id
        found = db.execute(statement.where(key).order_by(table.c.id.desc()).limit(50)).mappings().all()
        result["sections"][name] = serialize(db, table, found)
    audit(db, principal, "view", "employee_profile", employee_id)
    db.commit()
    return result


@router.get("/organization/hierarchy", tags=["Organization"])
def hierarchy(_: Principal = Depends(require("organization.read")), db: Session = Depends(get_db)):
    d, u, e = T["designations"], T["organizational_units"], T["employees"]
    counts = dict(db.execute(select(e.c.designation_id, func.count()).where(e.c.is_active.is_(True)).group_by(e.c.designation_id)).all())
    return {
        "designations": [{**r, "employees": counts.get(r["id"], 0)} for r in db.execute(
            select(d).where(d.c.is_active.is_(True)).order_by(d.c.hierarchy_level, d.c.id)).mappings()],
        "units": [dict(r) for r in db.execute(select(u).where(u.c.is_active.is_(True)).order_by(u.c.id)).mappings()]}


# ---------------------------------------------------------------- recruitment and appointment
@router.post("/recruitment/vacancies/{vacancy_id}/merit-list", tags=["Recruitment"])
def merit_list(vacancy_id: int, principal: Principal = Depends(require("recruitment.update")), db: Session = Depends(get_db)):
    """Rank candidates by average interview marks and fill the selection results."""
    vacancy = _visible(db, principal, "vacancies", vacancy_id)
    a, i, s = T["job_applications"], T["interview_records"], T["selection_results"]
    ranked = db.execute(select(a.c.id, a.c.application_number, func.avg(i.c.score).label("marks"))
                        .join(i, i.c.application_id == a.c.id)
                        .where(a.c.vacancy_id == vacancy_id, i.c.score.is_not(None))
                        .group_by(a.c.id, a.c.application_number).order_by(func.avg(i.c.score).desc(), a.c.id)).all()
    if not ranked:
        raise HTTPException(409, "Record interview marks first")
    result = []
    for rank, item in enumerate(ranked, start=1):
        status = "selected" if rank <= vacancy["vacancy_count"] else "waitlisted"
        found = db.scalar(select(s.c.id).where(s.c.application_id == item.id))
        values = dict(rank=rank, marks=money(item.marks), result_status=status)
        if found:
            update(db, "selection_results", found, **values)
        else:
            insert(db, "selection_results", application_id=item.id, **values)
        if status == "selected":
            update(db, "job_applications", item.id, status="selected")
        result.append({"application_number": item.application_number, **values})
    audit(db, principal, "merit_list", "vacancies", vacancy_id)
    db.commit()
    return result


class Joining(BaseModel):
    employee_number: str = Field(min_length=1, max_length=40)
    joining_date: date
    official_email: EmailStr | None = None


@router.post("/appointments/appointment_orders/{order_id}/join", status_code=201, tags=["Appointments"])
def join(order_id: int, payload: Joining, principal: Principal = Depends(require("appointments.create")),
         db: Session = Depends(get_db)):
    """Turn an approved appointment into an employee with probation, contract and draft salary."""
    order = row(db, "appointment_orders", order_id, "Appointment order", lock=True)
    if order["status"] != "approved":
        raise HTTPException(409, "The appointment order is not approved yet")
    j = T["employee_joinings"]
    if db.execute(select(j.c.id).where(j.c.appointment_order_id == order_id)).first():
        raise HTTPException(409, "This appointment has already been joined")
    employee_id = order["employee_id"]
    designation = row(db, "designations", order["designation_id"]) if order["designation_id"] else None
    try:
        if not employee_id:
            application = row(db, "job_applications", order["application_id"], "Application")
            candidate = row(db, "recruitment_candidates", application["candidate_id"])
            employee_id = insert(
                db, "employees", employee_number=payload.employee_number, person_id=candidate["person_id"],
                official_email=payload.official_email, designation=designation["name"] if designation else "Employee",
                designation_id=order["designation_id"], department_id=order["department_id"], campus_id=order["campus_id"],
                employment_category=order["employment_category"], pay_level=order["pay_level"], joining_date=payload.joining_date,
                employment_status="probation" if order["probation_months"] else "active")
            update(db, "job_applications", application["id"], status="appointed")
            update(db, "appointment_orders", order_id, employee_id=employee_id)
        insert(db, "employee_joinings", employee_id=employee_id, appointment_order_id=order_id, joining_date=payload.joining_date)
        if order["probation_months"]:
            insert(db, "probation_records", employee_id=employee_id, start_date=payload.joining_date,
                   end_date=add_months(payload.joining_date, order["probation_months"]), review_status="ongoing", status="draft")
        if order["contract_months"]:
            insert(db, "employment_contracts", employee_id=employee_id, contract_number=reference("CON"),
                   start_date=payload.joining_date, end_date=add_months(payload.joining_date, order["contract_months"]))
        if order["initial_basic"]:
            insert(db, "employee_salary", employee_id=employee_id, basic_salary=order["initial_basic"], pay_level=order["pay_level"],
                   grade_pay=order["grade_pay"], effective_from=payload.joining_date, approval_status="draft", status="draft")
        history(db, employee_id, "appointment", payload.joining_date, order["order_number"])
        audit(db, principal, "join", "appointment_orders", order_id)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Employee number or email is already in use") from None
    return {"employee_id": employee_id}


# ---------------------------------------------------------------- payroll
class PayrollPeriod(BaseModel):
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=2000, le=2100)


@router.post("/payroll/run", tags=["Payroll"])
def run_payroll(payload: PayrollPeriod, principal: Principal = Depends(require("payroll.create")), db: Session = Depends(get_db)):
    """Create (or recalculate) the draft payroll for a month."""
    p = T["payroll"]
    payroll_id = db.scalar(select(p.c.id).where(p.c.payroll_month == payload.month, p.c.payroll_year == payload.year))
    if not payroll_id:
        payroll_id = insert(db, "payroll", payroll_month=payload.month, payroll_year=payload.year, status="draft")
    result = payroll.calculate(db, payroll_id)
    audit(db, principal, "calculate", "payroll", payroll_id)
    db.commit()
    return result


class Payment(BaseModel):
    payment_date: date
    reference: str = Field(min_length=1, max_length=100)


@router.post("/payroll/{payroll_id}/pay", tags=["Payroll"])
def mark_paid(payroll_id: int, payload: Payment, principal: Principal = Depends(require("payroll.update")), db: Session = Depends(get_db)):
    """Record the bank payment of an approved payroll (no money is moved by this system)."""
    run = row(db, "payroll", payroll_id, "Payroll", lock=True)
    if run["status"] != "approved":
        raise HTTPException(409, "Only an approved payroll can be marked as paid")
    d = T["payroll_details"]
    for detail in db.execute(select(d).where(d.c.payroll_id == payroll_id)).mappings().all():
        insert(db, "bank_payment_records", employee_id=detail["employee_id"], payroll_detail_id=detail["id"], amount=detail["net_pay"],
               payment_date=payload.payment_date, payment_reference=f"{payload.reference}-{detail['employee_id']}", status="paid")
        update(db, "payroll_details", detail["id"], payment_status="paid")
    update(db, "payroll", payroll_id, status="paid", payment_date=payload.payment_date)
    audit(db, principal, "pay", "payroll", payroll_id, payload.model_dump())
    db.commit()
    return {"status": "paid"}


@router.get("/payroll/salary_slips/{slip_id}/pdf", tags=["Payroll"])
def slip_pdf(slip_id: int, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    principal.require("payroll.download")
    slip = _visible(db, principal, "salary_slips", slip_id)
    detail = row(db, "payroll_details", slip["payroll_detail_id"])
    run = row(db, "payroll", detail["payroll_id"])
    employee = serialize(db, T["employees"], [row(db, "employees", detail["employee_id"])])[0]
    breakdown = detail["breakdown"] or {}
    earnings = [["Basic pay", f"{detail['basic_pay']:.2f}"]] + [[k, v] for k, v in breakdown.get("earnings", {}).items()]
    earnings += [[n, f"{detail[f]:.2f}"] for n, f in (("Overtime", "overtime"), ("Arrears", "arrears"), ("Bonus", "bonus")) if detail[f]]
    deductions = [[k, v] for group in ("deductions", "tax", "pension") for k, v in breakdown.get(group, {}).items()]
    info = [["Slip number", slip["slip_number"]], ["Employee", employee["full_name"]], ["Employee ID", employee["employee_number"]],
            ["Designation", employee["designation"]], ["Department", employee.get("_labels", {}).get("department_id", "-")],
            ["Salary month", f"{month_name[run['payroll_month']]} {run['payroll_year']}"], ["Payment status", detail["payment_status"]]]
    totals = [["Gross salary", f"{detail['gross_pay']:.2f}"], ["Total deductions", f"{detail['deductions']:.2f}"], ["Net salary", f"{detail['net_pay']:.2f}"]]
    pdf = render.salary_slip(get_setting(db, "university_name"), info, earnings, deductions, totals)
    audit(db, principal, "download", "salary_slips", slip_id)
    db.commit()
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{slip["slip_number"]}.pdf"'})


# ---------------------------------------------------------------- eligibility and lifecycle
@router.post("/increments/increment_policies/{policy_id}/eligibility", tags=["Increments"])
def increment_list(policy_id: int, principal: Principal = Depends(require("increments.create")), db: Session = Depends(get_db)):
    result = lifecycle.increment_eligibility(db, row(db, "increment_policies", policy_id, "Policy"))
    db.commit()
    return result


@router.post("/increments/increment_policies/{policy_id}/propose", tags=["Increments"])
def increment_propose(policy_id: int, principal: Principal = Depends(require("increments.create")), db: Session = Depends(get_db)):
    count = lifecycle.propose_increments(db, row(db, "increment_policies", policy_id, "Policy"))
    audit(db, principal, "propose", "increment_policies", policy_id, {"created": count})
    db.commit()
    return {"created": count}


@router.post("/promotions/promotion_policies/{policy_id}/eligibility", tags=["Promotions"])
def promotion_list(policy_id: int, principal: Principal = Depends(require("promotions.create")), db: Session = Depends(get_db)):
    result = lifecycle.promotion_eligibility(db, row(db, "promotion_policies", policy_id, "Policy"))
    db.commit()
    return result


@router.post("/retirement/refresh", tags=["Retirement"])
def retirement_refresh(principal: Principal = Depends(require("retirement.create")), db: Session = Depends(get_db)):
    count = lifecycle.refresh_retirement(db)
    db.commit()
    return {"employees_checked": count}


@router.get("/retirement/settlement/{employee_id}", tags=["Retirement"])
def settlement_preview(employee_id: int, on: date | None = None, principal: Principal = Depends(require("retirement.verify")),
                       db: Session = Depends(get_db)):
    """Benefit estimate from the configured service rules."""
    _visible(db, principal, "employees", employee_id)
    return hooks.settlement(db, row(db, "employees", employee_id), on or today())


@router.post("/performance/employee_appraisals/{appraisal_id}/acknowledge", tags=["Performance"])
def acknowledge(appraisal_id: int, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    appraisal = row(db, "employee_appraisals", appraisal_id, "Appraisal")
    if appraisal["employee_id"] != principal.employee_id:
        raise HTTPException(403, "Only the appraised employee can acknowledge")
    if appraisal["status"] != "approved":
        raise HTTPException(409, "The appraisal is not final yet")
    update(db, "employee_appraisals", appraisal_id, acknowledged_at=now())
    audit(db, principal, "acknowledge", "employee_appraisals", appraisal_id)
    db.commit()
    return {"acknowledged": True}


# ---------------------------------------------------------------- approvals and notifications
@router.get("/approvals/inbox", tags=["Approvals"])
def inbox(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    """Every pending item this user can decide right now."""
    result = []
    for name, workflow in engine.WORKFLOWS.items():
        table = T[workflow.table]
        items = db.execute(select(table).where(table.c.status == "pending").order_by(table.c.id).limit(200)).mappings().all()
        for item in serialize(db, table, items):
            if engine.blocker(db, principal, name, item) is None:
                done, _ = engine.progress(db, name, item["id"])
                result.append({"workflow": name, "label": workflow.label, "table": workflow.table,
                               "module": RESOURCES[workflow.table].module, "record": item,
                               "step": engine.steps_for(db, name)[len(done)][0]})
    return result


@router.get("/me/notifications", tags=["Notifications"])
def my_notifications(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    n = T["notifications"]
    items = db.execute(select(n).where(n.c.user_id == principal.id).order_by(n.c.id.desc()).limit(100)).mappings().all()
    unread = db.scalar(select(func.count()).select_from(n).where(n.c.user_id == principal.id, n.c.read_at.is_(None)))
    return {"unread": unread, "items": [dict(i) for i in items]}


@router.post("/me/notifications/read", status_code=204, response_class=Response, tags=["Notifications"])
def read_notifications(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    n = T["notifications"]
    db.execute(n.update().where(n.c.user_id == principal.id, n.c.read_at.is_(None)).values(read_at=now()))
    db.commit()


@router.post("/notifications/scan", tags=["Notifications"])
def scan(principal: Principal = Depends(require("notifications.create")), db: Session = Depends(get_db)):
    created = lifecycle.scan_notifications(db)
    db.commit()
    return {"created": created}


# ---------------------------------------------------------------- dashboards
@router.get("/dashboard", tags=["Reports"])
def dashboard(view: str = "default", principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    """Headline numbers. Each figure appears only when the caller may read that data."""
    cards, breakdowns = [], {}

    def count(label, module, name, *where, link=None):
        scope = principal.scope(f"{module}.read")
        if not scope:
            return
        table = T[name]
        statement = select(func.count()).select_from(table)
        clause = visibility(table, principal, scope)
        if clause is not None:
            statement = statement.where(clause)
        for condition in where:
            statement = statement.where(condition(table))
        cards.append({"label": label, "value": db.scalar(statement), "link": link})

    active = lambda t: t.c.is_active.is_(True)
    pending = lambda t: t.c.status == "pending"
    definitions = {
        "employees": ("Employees", "employees", "employees", active, "employee-directory"),
        "departments": ("Departments", "university", "departments", None, "departments"),
        "faculties": ("Faculties", "university", "faculties", None, "faculties"),
        "recruitment": ("Open vacancies", "recruitment", "vacancies", lambda t: t.c.status == "open", "recruitment"),
        "appointments": ("Appointments pending", "appointments", "appointment_orders", pending, "appointments"),
        "probation": ("On probation", "appointments", "probation_records", lambda t: t.c.review_status == "ongoing", "probation"),
        "transfers": ("Transfers pending", "transfers", "transfer_requests", pending, "transfers"),
        "leave": ("Leave pending", "leave", "leave_applications", pending, "leave"),
        "attendance": ("Present today", "attendance", "employee_attendance", lambda t: (t.c.attendance_date == today()) & (t.c.status == "present"), "attendance"),
        "promotions": ("Promotions pending", "promotions", "promotion_proposals", pending, "promotions"),
        "promoted": ("Promotions approved", "promotions", "promotion_proposals", lambda t: t.c.status == "approved", "promotions"),
        "increments": ("Increments due", "increments", "increment_eligibility", lambda t: t.c.eligibility_status == "eligible", "salary-increments"),
        "retirement": ("Retiring soon", "retirement", "retirement_eligibility", lambda t: t.c.status.in_(["approaching", "due"]), "retirement"),
        "payroll": ("Payrolls awaiting approval", "payroll", "payroll", pending, "payroll"),
        "pension": ("Pension records", "pension", "pension_records", None, "pension"),
        "duties": ("Open duties", "duties", "employee_duty_assignments", lambda t: t.c.status.in_(["pending", "in_progress"]), "duties"),
        "overdue": ("Overdue duties", "duties", "employee_duty_assignments", lambda t: t.c.status.in_(["pending", "in_progress"]) & (t.c.due_date < today()), "duties"),
        "training": ("Training in progress", "training", "employee_training", lambda t: t.c.completion_status == "enrolled", "training"),
        "appraisals": ("Appraisals pending", "performance", "employee_appraisals", pending, "performance"),
        "grievances": ("Open grievances", "grievances", "employee_grievances", lambda t: t.c.status.not_in(["resolved", "closed"]), "grievances"),
        "committees": ("Committees", "university", "committees", None, "university-profile"),
        "authorities": ("Statutory authorities", "university", "statutory_authorities", None, "chancellor"),
    }
    views = {
        "chancellor": "employees departments faculties authorities committees retirement",
        "vice-chancellor": "employees departments faculties recruitment retirement promotions promoted",
        "registrar": "employees recruitment appointments transfers leave attendance promotions retirement",
        "hr": "employees recruitment probation attendance increments promotions appraisals retirement",
        "finance": "payroll increments pension retirement",
        "hod": "employees attendance duties overdue leave appraisals training promotions",
        "default": "employees departments leave duties overdue promotions grievances retirement",
    }
    for key in views.get(view, views["default"]).split():
        label, module, table, condition, link = definitions[key]
        count(label, module, table, *([condition] if condition else []), link=link)

    scope = principal.scope("employees.read")
    if scope and scope != "self":
        e, d = T["employees"], T["departments"]
        ids = employee_ids(principal, scope)
        for title, column, join_table in (("Employees by department", d.c.name, d), ("Employees by category", e.c.employment_category, None),
                                          ("Employees by designation", e.c.designation, None)):
            statement = select(column, func.count()).select_from(e).where(e.c.is_active.is_(True))
            if join_table is not None:
                statement = statement.outerjoin(d, d.c.id == e.c.department_id)
            if ids is not None:
                statement = statement.where(e.c.id.in_(ids))
            breakdowns[title] = [{"label": k or "Unassigned", "value": v} for k, v in db.execute(statement.group_by(column).order_by(func.count().desc()).limit(10))]
    if principal.scope("payroll.read") == "all" and view in ("finance", "vice-chancellor", "default"):
        d, p = T["payroll_details"], T["payroll"]
        breakdowns["Net salary paid by month"] = [{"label": f"{y}-{m:02d}", "value": v} for y, m, v in db.execute(
            select(p.c.payroll_year, p.c.payroll_month, func.sum(d.c.net_pay)).join(d, d.c.payroll_id == p.c.id)
            .where(p.c.status.in_(["approved", "paid"])).group_by(p.c.payroll_year, p.c.payroll_month)
            .order_by(p.c.payroll_year.desc(), p.c.payroll_month.desc()).limit(6))]
    return {"cards": cards, "breakdowns": breakdowns}


# ---------------------------------------------------------------- reports
@router.get("/reports", tags=["Reports"])
def report_list(principal: Principal = Depends(require("reports.read"))):
    return [{"key": k, "title": v[0]} for k, v in reports.REPORTS.items() if principal.can(f"{v[1]}.read")]


@router.get("/reports/{key}", tags=["Reports"])
def report(key: str, format: str = Query("json", pattern="^(json|csv|xlsx|pdf)$"), from_date: date | None = Query(None, alias="from"),
           to: date | None = None, department_id: int | None = None, principal: Principal = Depends(require("reports.read")),
           db: Session = Depends(get_db)):
    if key not in reports.REPORTS:
        raise HTTPException(404, "Unknown report")
    title, headers, rows = reports.run(db, principal, key, {"from": from_date, "to": to, "department_id": department_id})
    if format == "json":
        return {"title": title, "headers": headers, "rows": rows}
    principal.require("reports.export")
    insert(db, "generated_reports", report_type=key, format=format, generated_by_user_id=principal.id, generated_at=now(), row_count=len(rows))
    audit(db, principal, "export", "report", key, {"format": format})
    db.commit()
    if format == "csv":
        content, media = render.to_csv(headers, rows), "text/csv"
    elif format == "xlsx":
        content, media = render.to_xlsx(title, headers, rows), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    else:
        content, media = render.to_pdf(title, get_setting(db, "university_name"), headers, rows), "application/pdf"
    return Response(content, media_type=media, headers={"Content-Disposition": f'attachment; filename="{key}.{format}"'})

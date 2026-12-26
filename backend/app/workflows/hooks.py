"""Effects applied at submission and at final approval. All run inside the caller's transaction."""

from datetime import datetime, timedelta
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select

from app.core.security import now
from app.models import T
from app.services.common import (
    current_salary, deactivate_employee, history, insert, money, reference, row, service_years, today, update,
    working_days,
)
from app.services.notify import notify_employee
from app.utils.settings import get_setting


def _require(condition, message: str):
    if not condition:
        raise HTTPException(409, message)


# ---------------------------------------------------------------- leave
def leave_balance(db, employee_id: int, leave_type_id: int, year: int) -> dict:
    b = T["employee_leave_balances"]
    found = db.execute(select(b).where(b.c.employee_id == employee_id, b.c.leave_type_id == leave_type_id,
                                       b.c.leave_year == year).with_for_update()).mappings().first()
    if found:
        return dict(found)
    kind = row(db, "leave_types", leave_type_id, "Leave type")
    previous = db.execute(select(b).where(b.c.employee_id == employee_id, b.c.leave_type_id == leave_type_id,
                                          b.c.leave_year == year - 1)).mappings().first()
    carried = min(money(previous["available"]), money(kind["carry_forward_limit"])) if previous else money(0)
    accrued = money(kind["annual_entitlement"])
    record_id = insert(db, "employee_leave_balances", employee_id=employee_id, leave_type_id=leave_type_id,
                       leave_year=year, opening_balance=carried, accrued=accrued, used=0, available=carried + accrued)
    return row(db, "employee_leave_balances", record_id)


def _leave_days(db, item) -> list:
    employee = row(db, "employees", item["employee_id"])
    return working_days(db, item["start_date"], item["end_date"], employee["campus_id"],
                        get_setting(db, "weekly_off_days"))


def submit_leave(db, item, principal):
    _require(item["start_date"].year == item["end_date"].year, "Apply separately for each calendar year")
    days = _leave_days(db, item)
    _require(days, "The selected dates contain no working days")
    a = T["leave_applications"]
    clash = db.execute(select(a.c.id).where(
        a.c.employee_id == item["employee_id"], a.c.id != item["id"], a.c.status.in_(["pending", "approved"]),
        a.c.start_date <= item["end_date"], a.c.end_date >= item["start_date"])).first()
    _require(not clash, "These dates overlap another leave request")
    kind = row(db, "leave_types", item["leave_type_id"], "Leave type")
    _require(not kind["requires_document"] or item["document_key"], f"{kind['name']} needs a supporting document")
    if kind["annual_entitlement"]:
        balance = leave_balance(db, item["employee_id"], item["leave_type_id"], item["start_date"].year)
        _require(money(balance["available"]) >= len(days),
                 f"Only {money(balance['available'])} days available, {len(days)} requested")
    update(db, "leave_applications", item["id"], days_requested=len(days))


def approve_leave(db, item, principal):
    days = _leave_days(db, item)
    kind = row(db, "leave_types", item["leave_type_id"], "Leave type")
    balance = leave_balance(db, item["employee_id"], item["leave_type_id"], item["start_date"].year)
    if kind["annual_entitlement"]:
        _require(money(balance["available"]) >= len(days), "Leave balance is no longer sufficient")
    used = money(balance["used"]) + len(days)
    update(db, "employee_leave_balances", balance["id"], used=used,
           available=money(balance["opening_balance"]) + money(balance["accrued"]) - used)
    attendance = T["employee_attendance"]
    for day in days:
        existing = db.execute(select(attendance.c.id).where(attendance.c.employee_id == item["employee_id"],
                                                            attendance.c.attendance_date == day)).scalar()
        if existing:
            update(db, "employee_attendance", existing, status="on_leave")
        else:
            insert(db, "employee_attendance", employee_id=item["employee_id"], attendance_date=day, status="on_leave")


# ---------------------------------------------------------------- attendance
def attendance_metrics(db, check_in, check_out) -> dict:
    parse = lambda value: datetime.strptime(value, "%H:%M").time()
    minutes = lambda t: t.hour * 60 + t.minute
    start, end = parse(get_setting(db, "work_start_time")), parse(get_setting(db, "work_end_time"))
    worked = minutes(check_out) - minutes(check_in) if check_in and check_out else None
    if worked is not None and worked < 0:
        raise HTTPException(422, "Check-out cannot be before check-in")
    return {
        "working_minutes": worked,
        "overtime_minutes": max(0, worked - int(get_setting(db, "standard_work_minutes"))) if worked else 0,
        "late_minutes": max(0, minutes(check_in) - minutes(start)) if check_in else 0,
        "early_departure_minutes": max(0, minutes(end) - minutes(check_out)) if check_out else 0,
    }


def submit_correction(db, item, principal):
    attendance = row(db, "employee_attendance", item["attendance_id"], "Attendance record")
    _require(attendance["employee_id"] == item["employee_id"], "That attendance record belongs to someone else")


def approve_correction(db, item, principal):
    attendance = row(db, "employee_attendance", item["attendance_id"], lock=True)
    check_in = item["requested_check_in"] or attendance["check_in"]
    check_out = item["requested_check_out"] or attendance["check_out"]
    update(db, "employee_attendance", attendance["id"], check_in=check_in, check_out=check_out, status="present",
           verified_by_user_id=principal.id, **attendance_metrics(db, check_in, check_out))


# ---------------------------------------------------------------- salary, increment
def apply_salary(db, salary: dict, principal, reason: str, approval_ref: str | None = None):
    """Make `salary` the approved salary from its effective date, keeping every earlier row."""
    s = T["employee_salary"]
    employee_id, effective = salary["employee_id"], salary["effective_from"]
    previous = db.execute(select(s).where(
        s.c.employee_id == employee_id, s.c.approval_status == "approved", s.c.id != salary["id"])
        .order_by(s.c.effective_from.desc()).with_for_update()).mappings().first()
    if previous:
        _require(previous["effective_from"] < effective,
                 "The effective date must be after the current salary's effective date")
        update(db, "employee_salary", previous["id"], effective_until=effective - timedelta(days=1), status="superseded")
    update(db, "employee_salary", salary["id"], approval_status="approved", status="approved")
    if salary["pay_level"]:
        update(db, "employees", employee_id, pay_level=salary["pay_level"])
    if previous:
        revision = insert(db, "salary_revisions", employee_id=employee_id, previous_basic=previous["basic_salary"],
                          revised_basic=salary["basic_salary"], effective_date=effective, reason=reason,
                          approval_reference=approval_ref, salary_order=approval_ref or reference("SAL"),
                          approved_by_user_id=principal.id)
        _arrears(db, employee_id, revision, effective, money(salary["basic_salary"]))
    history(db, employee_id, "salary_revision", effective, approval_ref, reason)


def _arrears(db, employee_id: int, revision_id: int, effective, new_basic: Decimal):
    """Difference in basic for months already run at the old rate (allowances are not restated)."""
    p, d = T["payroll"], T["payroll_details"]
    paid = db.execute(select(p.c.payroll_year, p.c.payroll_month, d.c.basic_pay).join(d, d.c.payroll_id == p.c.id)
                      .where(d.c.employee_id == employee_id, p.c.status.in_(["approved", "paid"]))).all()
    months = [(y, m, basic) for y, m, basic in paid if (y, m) >= (effective.year, effective.month)]
    amount = sum((new_basic - money(basic) for _, _, basic in months), Decimal(0))
    if amount > 0:
        first, last = min(months)[:2], max(months)[:2]
        insert(db, "salary_arrears", employee_id=employee_id, salary_revision_id=revision_id,
               from_date=effective.replace(year=first[0], month=first[1], day=1),
               to_date=today().replace(year=last[0], month=last[1], day=28), amount=amount, status="pending")


def submit_salary(db, item, principal):
    update(db, "employee_salary", item["id"], approval_status="pending")


def approve_salary(db, item, principal):
    apply_salary(db, item, principal, "Salary approval")


def submit_increment(db, item, principal):
    salary = current_salary(db, item["employee_id"])
    _require(salary, "The employee has no approved salary to increment")
    update(db, "increment_proposals", item["id"], current_basic=salary["basic_salary"])


def approve_increment(db, item, principal):
    salary = current_salary(db, item["employee_id"])
    _require(salary, "The employee has no approved salary to increment")
    order = reference("INC")
    new_basic = money(salary["basic_salary"]) + money(item["proposed_amount"])
    new_id = insert(db, "employee_salary", employee_id=item["employee_id"], basic_salary=new_basic,
                    salary_structure_id=salary["salary_structure_id"], pay_level=salary["pay_level"],
                    pay_band=salary["pay_band"], grade_pay=salary["grade_pay"],
                    effective_from=item["effective_date"], approval_status="pending", status="pending")
    apply_salary(db, row(db, "employee_salary", new_id), principal, item["reason"] or "Annual increment", order)
    update(db, "increment_proposals", item["id"], order_number=order)


# ---------------------------------------------------------------- promotion, transfer
def change_designation(db, employee: dict, designation_id: int, effective, order: str):
    h = T["designation_history"]
    designation = row(db, "designations", designation_id, "Designation")
    open_rows = db.execute(select(h.c.id).where(h.c.employee_id == employee["id"], h.c.end_date.is_(None))).scalars().all()
    if not open_rows:
        insert(db, "designation_history", employee_id=employee["id"], designation_id=employee["designation_id"],
               designation_name=employee["designation"], start_date=employee["joining_date"] or effective,
               end_date=effective - timedelta(days=1))
    for record_id in open_rows:
        update(db, "designation_history", record_id, end_date=effective - timedelta(days=1))
    insert(db, "designation_history", employee_id=employee["id"], designation_id=designation_id,
           designation_name=designation["name"], start_date=effective, order_reference=order)
    update(db, "employees", employee["id"], designation=designation["name"], designation_id=designation_id)


def approve_promotion(db, item, principal):
    employee = row(db, "employees", item["employee_id"], lock=True)
    order, effective = reference("PRO"), today()
    insert(db, "promotion_orders", employee_id=employee["id"], proposal_id=item["id"], order_number=order,
           effective_date=effective, designation_id=item["proposed_designation_id"], pay_level=item["proposed_pay_level"])
    change_designation(db, employee, item["proposed_designation_id"], effective, order)
    extra = {}
    if item["proposed_pay_level"]:
        extra["pay_level"] = item["proposed_pay_level"]
    if item["new_reporting_employee_id"]:
        extra["reporting_employee_id"] = item["new_reporting_employee_id"]
    if extra:
        update(db, "employees", employee["id"], **extra)
    history(db, employee["id"], "promotion", effective, order, f"From {employee['designation']}")


def submit_transfer(db, item, principal):
    employee = row(db, "employees", item["employee_id"])
    update(db, "transfer_requests", item["id"], current_campus_id=employee["campus_id"],
           current_department_id=employee["department_id"], current_designation_id=employee["designation_id"])
    _require(item["new_campus_id"] or item["new_department_id"] or item["external_institution"],
             "Choose a new campus, department or institution")


def approve_transfer(db, item, principal):
    employee = row(db, "employees", item["employee_id"], lock=True)
    order = reference("TRF")
    insert(db, "transfer_orders", employee_id=employee["id"], request_id=item["id"], order_number=order,
           effective_date=item["effective_date"])
    changes = {}
    if item["new_campus_id"]:
        changes["campus_id"] = item["new_campus_id"]
    if item["new_department_id"]:
        changes["department_id"] = item["new_department_id"]
    if changes:
        update(db, "employees", employee["id"], **changes)
    if item["new_designation_id"]:
        change_designation(db, employee, item["new_designation_id"], item["effective_date"], order)
    history(db, employee["id"], "transfer", item["effective_date"], order, item["reason"])
    if item["transfer_type"] == "Interinstitutional" and item["external_institution"]:
        deactivate_employee(db, employee["id"], "separated")


# ---------------------------------------------------------------- appraisal, probation, appointment
def submit_appraisal(db, item, principal):
    s, c = T["appraisal_scores"], T["appraisal_criteria"]
    scores = db.execute(select(s.c.score, c.c.weight).join(c, c.c.id == s.c.criterion_id)
                        .where(s.c.appraisal_id == item["id"])).all()
    total = sum(Decimal(w) for _, w in scores)
    if total:
        update(db, "employee_appraisals", item["id"],
               overall_score=money(sum(Decimal(v) * Decimal(w) for v, w in scores) / total))


def approve_appraisal(db, item, principal):
    history(db, item["employee_id"], "appraisal", today(), None, f"Overall score {item['overall_score']}")


def approve_probation(db, item, principal):
    employee = row(db, "employees", item["employee_id"], lock=True)
    extended = item["extended_to"] and item["extended_to"] > item["end_date"]
    order = item["confirmation_order"] or reference("EXT" if extended else "CNF")
    update(db, "probation_records", item["id"], review_status="extended" if extended else "confirmed",
           decision_date=today(), confirmation_order=order, reviewed_by_user_id=principal.id)
    if extended:
        insert(db, "probation_records", employee_id=employee["id"], start_date=item["end_date"] + timedelta(days=1),
               end_date=item["extended_to"], review_status="ongoing", status="draft")
    else:
        category = "Permanent" if employee["employment_category"] == "Probationary" else employee["employment_category"]
        update(db, "employees", employee["id"], employment_status="active", employment_category=category)
    history(db, employee["id"], "probation_extended" if extended else "confirmation", today(), order)


def approve_appointment(db, item, principal):
    _require(item["application_id"] or item["employee_id"], "Link the order to an application or an employee")
    if item["employee_id"]:
        history(db, item["employee_id"], "appointment", item["start_date"] or item["issued_at"], item["order_number"])


# ---------------------------------------------------------------- payroll
def submit_payroll(db, item, principal):
    d = T["payroll_details"]
    _require(db.scalar(select(func.count()).select_from(d).where(d.c.payroll_id == item["id"])),
             "Run the calculation first: this payroll has no employees")


def approve_payroll(db, item, principal):
    d, arrears = T["payroll_details"], T["salary_arrears"]
    update(db, "payroll", item["id"], approved_by_user_id=principal.id, processed_at=now())
    for detail in db.execute(select(d).where(d.c.payroll_id == item["id"])).mappings().all():
        number = f"SLIP-{item['payroll_year']}{item['payroll_month']:02d}-{detail['employee_id']:06d}"
        insert(db, "salary_slips", employee_id=detail["employee_id"], payroll_detail_id=detail["id"],
               slip_number=number, generated_at=now())
        notify_employee(db, detail["employee_id"], "Salary processed",
                        f"Your salary slip {number} is available.", f"slip:{number}")
    db.execute(arrears.update().where(arrears.c.payroll_id == item["id"]).values(status="paid"))


# ---------------------------------------------------------------- retirement and exit
CLEARANCES = ["Department", "Finance", "HR", "Library", "IT", "Stores"]
RETIREMENT_CHECKS = ["dob_verified", "appointment_verified", "service_history_verified", "leave_verified",
                     "salary_verified", "pension_verified", "gratuity_verified", "dues_verified"]


def submit_retirement(db, item, principal):
    c = T["retirement_clearances"]
    existing = set(db.scalars(select(c.c.clearance_type).where(c.c.retirement_case_id == item["id"])))
    for kind in CLEARANCES:
        if kind not in existing:
            insert(db, "retirement_clearances", employee_id=item["employee_id"], retirement_case_id=item["id"],
                   clearance_type=kind, status="pending")


def check_retirement_ready(db, item):
    missing = [name.replace("_", " ") for name in RETIREMENT_CHECKS if not item[name]]
    _require(not missing, "Verification still pending: " + ", ".join(missing))
    c = T["retirement_clearances"]
    open_items = list(db.scalars(select(c.c.clearance_type).where(
        c.c.retirement_case_id == item["id"], c.c.status != "cleared")))
    _require(not open_items, "Clearances pending: " + ", ".join(open_items))


def settlement(db, employee: dict, on) -> dict:
    """Benefit figures from configured service rules and verified salary data."""
    salary = current_salary(db, employee["id"], on) or current_salary(db, employee["id"])
    basic = money(salary["basic_salary"]) if salary else money(0)
    years = service_years(employee["joining_date"], on)
    gratuity = money(0)
    if years >= Decimal(str(get_setting(db, "gratuity_min_service_years"))):
        daily = basic / Decimal(str(get_setting(db, "gratuity_month_days")))
        gratuity = min(money(daily * Decimal(str(get_setting(db, "gratuity_days_per_year"))) * int(years)),
                       money(get_setting(db, "gratuity_cap")))
    b, lt = T["employee_leave_balances"], T["leave_types"]
    earned = db.execute(select(b.c.available).join(lt, lt.c.id == b.c.leave_type_id).where(
        b.c.employee_id == employee["id"], lt.c.name == get_setting(db, "leave_encashment_type"))
        .order_by(b.c.leave_year.desc())).scalar() or 0
    days = min(money(earned), money(get_setting(db, "leave_encashment_max_days")))
    pf = T["provident_fund_records"]
    fund = db.execute(select(pf.c.balance).where(pf.c.employee_id == employee["id"]).order_by(pf.c.id.desc())).scalar()
    return {"gratuity": gratuity, "leave_encashment": money(basic / 30 * days), "provident_fund": money(fund),
            "service_years": years,
            "pension_eligible": years >= Decimal(str(get_setting(db, "pension_min_service_years")))}


def _close_service(db, employee_id: int, exit_type: str, effective, order: str, reason: str | None) -> int:
    e = T["employee_exit_records"]
    existing = db.execute(select(e.c.id).where(e.c.employee_id == employee_id, e.c.status == "approved")).scalar()
    _require(not existing, "This employee already has an approved exit")
    status = {"Resignation": "resigned", "Death in service": "deceased", "Superannuation": "retired",
              "Voluntary retirement": "retired"}.get(exit_type, "separated")
    deactivate_employee(db, employee_id, status)
    history(db, employee_id, "exit", effective, order, f"{exit_type}. {reason or ''}".strip())
    return 0


def _settle(db, employee_id: int, exit_id: int, figures: dict):
    gross = figures["gratuity"] + figures["leave_encashment"] + figures["provident_fund"]
    insert(db, "final_settlements", employee_id=employee_id, exit_record_id=exit_id,
           settlement_reference=reference("SET"), gratuity=figures["gratuity"],
           leave_encashment=figures["leave_encashment"], provident_fund=figures["provident_fund"],
           gross_amount=gross, deductions=0, net_amount=gross, status="pending")


def approve_retirement(db, item, principal):
    check_retirement_ready(db, item)
    employee = row(db, "employees", item["employee_id"], lock=True)
    order = reference("RET")
    figures = settlement(db, employee, item["retirement_date"])
    _close_service(db, employee["id"], item["retirement_type"], item["retirement_date"], order, None)
    exit_id = insert(db, "employee_exit_records", employee_id=employee["id"], exit_type=item["retirement_type"],
                     effective_date=item["retirement_date"], order_reference=order, status="approved")
    _settle(db, employee["id"], exit_id, figures)
    insert(db, "gratuity_records", employee_id=employee["id"], retirement_case_id=item["id"],
           service_years=figures["service_years"], eligible_amount=figures["gratuity"], status="pending")
    if figures["pension_eligible"]:
        insert(db, "pension_records", employee_id=employee["id"], retirement_case_id=item["id"],
               pension_reference=reference("PEN"), effective_from=item["retirement_date"], status="pending")
    update(db, "retirement_cases", item["id"], order_number=order, service_certificate_number=reference("SVC"))


def approve_exit(db, item, principal):
    employee = row(db, "employees", item["employee_id"], lock=True)
    order = item["order_reference"] or reference("EXT")
    figures = settlement(db, employee, item["effective_date"])
    _close_service(db, employee["id"], item["exit_type"], item["effective_date"], order, item["reason"])
    update(db, "employee_exit_records", item["id"], order_reference=order)
    _settle(db, employee["id"], item["id"], figures)


# ---------------------------------------------------------------- profile corrections
CORRECTABLE = {"first_name", "middle_name", "last_name", "full_legal_name", "date_of_birth", "gender",
               "nationality", "personal_email", "phone", "permanent_address", "present_address", "marital_status"}


def submit_profile_correction(db, item, principal):
    _require(item["field_name"] in CORRECTABLE, "Correctable fields: " + ", ".join(sorted(CORRECTABLE)))


def approve_profile_correction(db, item, principal):
    employee = row(db, "employees", item["employee_id"])
    value = item["requested_value"]
    if item["field_name"] == "date_of_birth":
        try:
            value = datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(422, "Date of birth must be written as YYYY-MM-DD") from None
    update(db, "persons", employee["person_id"], **{item["field_name"]: value})

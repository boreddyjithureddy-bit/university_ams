"""The 24 institutional reports. Each returns (column titles, rows) limited to the caller's scope."""

from sqlalchemy import func, select

from app.models import T
from app.repositories.scope import visibility
from app.services.records import serialize

# key: (title, permission module, table, columns, filters)
# A column is a field name, or "person.<field>" for the employee's personal record.
STAFF = ["employee_number", "full_name", "designation", "department_id", "employment_category", "employment_status"]

REPORTS = {
    "employees": ("Complete employee list", "employees", "employees", STAFF + ["campus_id", "official_email", "joining_date"], {}),
    "personal": ("Employee personal information", "persons", "employees", ["employee_number", "full_name", "person.date_of_birth", "person.gender", "person.phone", "person.personal_email", "person.present_address", "person.district", "person.state", "person.postal_code"], {}),
    "qualifications": ("Professional qualifications", "professional", "employee_qualifications", ["employee_id", "level", "qualification", "specialization", "institution", "completion_year", "score", "verification_status"], {}),
    "department-employees": ("Department-wise employees", "employees", "employees", ["department_id"] + STAFF[:3] + STAFF[4:], {}),
    "designation-employees": ("Designation-wise employees", "employees", "employees", ["designation"] + STAFF[:2] + STAFF[3:], {}),
    "recruitment": ("Recruitment", "recruitment", "vacancies", ["vacancy_code", "title", "notification_id", "department_id", "designation_id", "vacancy_count", "employment_category", "status"], {}),
    "joinings": ("New joinings", "employees", "employees", STAFF + ["joining_date"], {}),
    "probation": ("Probation", "appointments", "probation_records", ["employee_id", "start_date", "end_date", "extended_to", "review_status", "decision_date", "confirmation_order"], {}),
    "attendance": ("Employee attendance", "attendance", "employee_attendance", ["employee_id", "attendance_date", "check_in", "check_out", "working_minutes", "overtime_minutes", "late_minutes", "early_departure_minutes", "status", "source"], {}),
    "leave": ("Leave", "leave", "leave_applications", ["employee_id", "leave_type_id", "start_date", "end_date", "days_requested", "status"], {}),
    "salary": ("Salary", "payroll", "payroll_details", ["employee_id", "payroll_id", "basic_pay", "allowances", "overtime", "arrears", "bonus", "deductions", "tax", "gross_pay", "net_pay", "payment_status"], {}),
    "increments": ("Annual increments", "increments", "increment_proposals", ["employee_id", "current_basic", "proposed_amount", "effective_date", "order_number", "status"], {}),
    "promotions": ("Promotions", "promotions", "promotion_proposals", ["employee_id", "promotion_category", "proposed_designation_id", "proposed_pay_level", "proposed_at", "status"], {}),
    "transfers": ("Transfers", "transfers", "transfer_requests", ["employee_id", "transfer_type", "current_department_id", "new_department_id", "current_campus_id", "new_campus_id", "effective_date", "status"], {}),
    "appraisals": ("Performance appraisals", "performance", "employee_appraisals", ["employee_id", "cycle_id", "overall_score", "status", "acknowledged_at"], {}),
    "training": ("Training", "training", "employee_training", ["employee_id", "program_id", "completion_status", "assessment_result", "certification", "expenditure"], {}),
    "retirement-eligibility": ("Retirement eligibility", "retirement", "retirement_eligibility", ["employee_id", "expected_retirement_date", "retirement_age", "service_commencement_date", "qualifying_service_years", "pension_eligible", "status"], {}),
    "retired": ("Retired employees", "retirement", "employees", STAFF[:5] + ["joining_date"], {"employment_status": "retired"}),
    "pensions": ("Pension", "pension", "pension_records", ["employee_id", "pension_reference", "monthly_amount", "effective_from", "last_paid_on", "total_paid", "status"], {}),
    "department-expenditure": ("Department salary expenditure", "payroll", "payroll_details", ["department", "year", "month", "employees", "gross_pay", "net_pay"], {}),
    "duties": ("Duty completion", "duties", "employee_duty_assignments", ["employee_id", "duty_id", "assigned_at", "due_date", "completed_at", "completion_percent", "status", "supervisor_remarks"], {}),
    "access": ("Access permissions", "permissions", "users", ["email", "employee", "role", "scope", "expires_at", "active"], {}),
    "audit": ("Audit trail", "audit", "audit_logs", ["created_at", "actor_user_id", "action", "resource_type", "resource_id"], {}),
    "service-history": ("Employee service history", "employees", "employee_service_history", ["employee_id", "event_type", "effective_date", "reference", "details"], {}),
}

DATE_COLUMN = {"joinings": "joining_date", "attendance": "attendance_date", "leave": "start_date", "increments": "effective_date",
               "promotions": "proposed_at", "transfers": "effective_date", "service-history": "effective_date",
               "audit": "created_at", "duties": "assigned_at", "retirement-eligibility": "expected_retirement_date"}


def title_of(column: str) -> str:
    return column.removeprefix("person.").removesuffix("_id").replace("_", " ").title()


def run(db, principal, key: str, filters: dict) -> tuple[str, list[str], list[list]]:
    title, module, table_name, columns, fixed = REPORTS[key]
    principal.require("reports.read")
    scope = principal.require(f"{module}.read")
    headers = [title_of(c) for c in columns]
    if key == "access":
        return title, headers, _access(db)
    if key == "department-expenditure":
        return title, headers, _expenditure(db, principal, scope, filters)
    table = T[table_name]
    statement = select(table)
    clause = visibility(table, principal, scope)
    if clause is not None:
        statement = statement.where(clause)
    for name, value in fixed.items():
        statement = statement.where(table.c[name] == value)
    date_column = DATE_COLUMN.get(key)
    if date_column and filters.get("from"):
        statement = statement.where(table.c[date_column] >= filters["from"])
    if date_column and filters.get("to"):
        statement = statement.where(func.date(table.c[date_column]) <= filters["to"])
    if filters.get("department_id"):
        e = T["employees"]
        in_department = select(e.c.id).where(e.c.department_id == filters["department_id"])
        if table_name == "employees":
            statement = statement.where(table.c.department_id == filters["department_id"])
        elif "employee_id" in table.c:
            statement = statement.where(table.c.employee_id.in_(in_department))
    order = {"department-employees": table.c.get("department_id"), "designation-employees": table.c.get("designation")}.get(key)
    rows = serialize(db, table, db.execute(statement.order_by(order if order is not None else table.c.id)).mappings().all())
    personal = {}
    if any(c.startswith("person.") for c in columns):
        p = T["persons"]
        personal = {r["id"]: r for r in db.execute(select(p).where(p.c.id.in_([x["person_id"] for x in rows]))).mappings()}

    def cell(record, column):
        if column.startswith("person."):
            return personal[record["person_id"]][column[7:]]
        return record.get("_labels", {}).get(column, record.get(column))

    return title, headers, [[cell(r, c) for c in columns] for r in rows]


def _access(db) -> list[list]:
    u, ur, r = T["users"], T["user_roles"], T["roles"]
    return [list(row) for row in db.execute(
        select(u.c.email, u.c.employee_id, r.c.name, r.c.scope, ur.c.expires_at, u.c.is_active)
        .join(ur, ur.c.user_id == u.c.id).join(r, r.c.id == ur.c.role_id).order_by(u.c.email))]


def _expenditure(db, principal, scope, filters) -> list[list]:
    d, p, e, dep = T["payroll_details"], T["payroll"], T["employees"], T["departments"]
    statement = (select(dep.c.name, p.c.payroll_year, p.c.payroll_month, func.count(), func.sum(d.c.gross_pay), func.sum(d.c.net_pay))
                 .select_from(d).join(p, p.c.id == d.c.payroll_id).join(e, e.c.id == d.c.employee_id)
                 .outerjoin(dep, dep.c.id == e.c.department_id).where(p.c.status.in_(["approved", "paid"]))
                 .group_by(dep.c.name, p.c.payroll_year, p.c.payroll_month).order_by(p.c.payroll_year, p.c.payroll_month))
    clause = visibility(d, principal, scope)
    if clause is not None:
        statement = statement.where(clause)
    if filters.get("department_id"):
        statement = statement.where(e.c.department_id == filters["department_id"])
    return [[row[0] or "Unassigned", *row[1:]] for row in db.execute(statement)]

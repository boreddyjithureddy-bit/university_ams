"""Row-level visibility: which records a principal may touch for a permission scope."""

from sqlalchemy import false, or_, select

from app.models import T


def employee_ids(principal, scope: str):
    """Sub-select of employee ids visible at this scope (None means everything)."""
    e = T["employees"]
    if scope == "all":
        return None
    own = select(e.c.id).where(e.c.id == (principal.employee_id or 0))
    if scope == "self" or not principal.department_id:
        return own
    if scope == "department":
        return select(e.c.id).where(or_(e.c.department_id == principal.department_id, e.c.id == principal.employee_id))
    d = T["departments"]
    faculty = select(d.c.faculty_id).where(d.c.id == principal.department_id).scalar_subquery()
    departments = select(d.c.id).where(or_(d.c.faculty_id == faculty, d.c.id == principal.department_id))
    return select(e.c.id).where(or_(e.c.department_id.in_(departments), e.c.id == principal.employee_id))


def visibility(table, principal, scope: str):
    """WHERE clause limiting `table` to the principal's scope, or None when unrestricted."""
    ids = employee_ids(principal, scope)
    if ids is None:
        return None
    name = table.name
    if name == "employees":
        return table.c.id.in_(ids)
    e = T["employees"]
    person_ids = select(e.c.person_id).where(e.c.id.in_(ids))
    if name == "persons":
        return table.c.id.in_(person_ids)
    clauses = []
    if "employee_id" in table.c:
        clauses.append(table.c.employee_id.in_(ids))
    if "person_id" in table.c:
        clauses.append(table.c.person_id.in_(person_ids))
    if "user_id" in table.c:
        clauses.append(table.c.user_id == principal.id)
    if clauses:
        return or_(*clauses)
    # Reference data (departments, leave types, policies ...) is readable by everyone
    # who holds the permission; organisation-wide operational records are not.
    return false() if name in RESTRICTED else None


RESTRICTED = {
    "recruitment_candidates", "job_applications", "interview_records", "selection_results",
    "selection_committees", "appointment_orders", "payroll", "approval_records", "generated_reports",
    "audit_logs", "access_audit_logs", "login_history",
}

"""Configurable multi-level approvals with separation of duties."""

from dataclasses import dataclass
from typing import Callable

from fastapi import HTTPException
from sqlalchemy import select

from app.core.security import now
from app.models import T
from app.repositories.scope import employee_ids
from app.services.common import insert, row, update
from app.services.notify import notify, notify_employee, users_with
from app.utils.audit import audit
from app.workflows import hooks


@dataclass(frozen=True)
class Workflow:
    table: str
    label: str
    steps: tuple  # (label, capability)
    on_submit: Callable | None = None
    on_approve: Callable | None = None
    financial: bool = False  # the submitter may not give any approval


WORKFLOWS = {
    "leave": Workflow("leave_applications", "Leave", (("HOD review", "approve.hod"), ("Reporting officer recommendation", "approve.reporting"), ("HR entitlement check", "approve.hr"), ("Competent authority", "approve.authority")), hooks.submit_leave, hooks.approve_leave),
    "attendance_correction": Workflow("attendance_corrections", "Attendance correction", (("Supervisor verification", "approve.reporting"),), hooks.submit_correction, hooks.approve_correction),
    "profile_correction": Workflow("profile_correction_requests", "Profile correction", (("HR verification", "approve.hr"),), hooks.submit_profile_correction, hooks.approve_profile_correction),
    "appointment": Workflow("appointment_orders", "Appointment", (("HR verification", "approve.hr"), ("Competent authority", "approve.authority")), None, hooks.approve_appointment),
    "probation": Workflow("probation_records", "Probation", (("HOD recommendation", "approve.hod"), ("HR recommendation", "approve.hr"), ("Competent authority", "approve.authority")), None, hooks.approve_probation),
    "salary": Workflow("employee_salary", "Salary", (("Finance verification", "approve.finance"), ("Competent authority", "approve.authority")), hooks.submit_salary, hooks.approve_salary, True),
    "payroll": Workflow("payroll", "Payroll", (("Finance verification", "approve.finance"), ("Competent authority", "approve.authority")), hooks.submit_payroll, hooks.approve_payroll, True),
    "increment": Workflow("increment_proposals", "Increment", (("HOD recommendation", "approve.hod"), ("HR verification", "approve.hr"), ("Finance verification", "approve.finance"), ("Competent authority", "approve.authority")), hooks.submit_increment, hooks.approve_increment, True),
    "promotion": Workflow("promotion_proposals", "Promotion", (("HOD recommendation", "approve.hod"), ("Dean recommendation", "approve.dean"), ("HR verification", "approve.hr"), ("Screening committee", "approve.committee"), ("Competent authority", "approve.authority")), None, hooks.approve_promotion, True),
    "transfer": Workflow("transfer_requests", "Transfer", (("HOD recommendation", "approve.hod"), ("HR verification", "approve.hr"), ("Competent authority", "approve.authority")), hooks.submit_transfer, hooks.approve_transfer),
    "appraisal": Workflow("employee_appraisals", "Appraisal", (("Reporting officer assessment", "approve.reporting"), ("HOD assessment", "approve.hod"), ("Dean review", "approve.dean"), ("HR verification", "approve.hr"), ("Competent authority", "approve.authority")), hooks.submit_appraisal, hooks.approve_appraisal),
    "retirement": Workflow("retirement_cases", "Retirement", (("HR clearance", "approve.hr"), ("Finance clearance", "approve.finance"), ("Competent authority", "approve.authority")), hooks.submit_retirement, hooks.approve_retirement),
    "exit": Workflow("employee_exit_records", "Employee exit", (("HR verification", "approve.hr"), ("Finance verification", "approve.finance"), ("Competent authority", "approve.authority")), None, hooks.approve_exit),
}


def steps_for(db, name: str) -> list[tuple[str, str]]:
    """The university's configured steps, falling back to the built-in defaults."""
    t = T["approval_workflows"]
    configured = db.execute(select(t.c.name, t.c.permission_code).where(
        t.c.resource_type == name, t.c.status == "active").order_by(t.c.step_order, t.c.id)).all()
    return [tuple(step) for step in configured] or list(WORKFLOWS[name].steps)


def progress(db, name: str, record_id: int) -> tuple[list, int | None]:
    """Approval records of the current submission round, and who submitted it."""
    t = T["approval_records"]
    records = db.execute(select(t).where(t.c.resource_type == name, t.c.resource_id == record_id)
                         .order_by(t.c.id)).mappings().all()
    starts = [i for i, r in enumerate(records) if r["decision"] == "submitted"]
    if not starts:
        return [], None
    current = records[starts[-1]:]
    return [dict(r) for r in current[1:]], current[0]["approver_user_id"]


def _lock(db, name: str, record_id: int) -> dict:
    return row(db, WORKFLOWS[name].table, record_id, WORKFLOWS[name].label, lock=True)


def submit(db, principal, name: str, record_id: int) -> dict:
    workflow = WORKFLOWS[name]
    item = _lock(db, name, record_id)
    if item["status"] not in ("draft", "rejected"):
        raise HTTPException(409, f"Only drafts can be submitted; this is {item['status']}")
    if workflow.on_submit:
        workflow.on_submit(db, item, principal)
    update(db, workflow.table, record_id, status="pending")
    insert(db, "approval_records", resource_type=name, resource_id=record_id, step_order=0,
           approver_user_id=principal.id, decision="submitted", decided_at=now())
    audit(db, principal, "submit", name, record_id)
    _notify_next(db, name, item, 0)
    return describe(db, principal, name, record_id)


def _notify_next(db, name: str, item: dict, index: int):
    steps = steps_for(db, name)
    department = None
    if item.get("employee_id"):
        department = row(db, "employees", item["employee_id"])["department_id"]
    label, capability = steps[index]
    for user_id in users_with(db, capability, department):
        notify(db, user_id, f"{WORKFLOWS[name].label} approval pending",
               f"Record #{item['id']} is waiting for: {label}.")


def blocker(db, principal, name: str, item: dict) -> str | None:
    """Why this principal cannot decide the current step (None if they can)."""
    if item["status"] != "pending":
        return "Not awaiting approval"
    steps = steps_for(db, name)
    done, submitter = progress(db, name, item["id"])
    if len(done) >= len(steps):
        return "All steps are complete"
    label, capability = steps[len(done)]
    subject = None
    if item.get("employee_id"):
        subject = row(db, "employees", item["employee_id"])
        if subject["id"] == principal.employee_id:
            return "You cannot act on your own request"
    is_reporting_officer = bool(subject and principal.employee_id
                                and subject["reporting_employee_id"] == principal.employee_id)
    if not (capability == "approve.reporting" and is_reporting_officer):
        if not principal.can(capability):
            return f"Waiting for: {label}"
        ids = employee_ids(principal, principal.scope(capability))
        if ids is not None and (not subject or subject["id"] not in set(db.scalars(ids))):
            return "This employee is outside your department"
    if len(done) == len(steps) - 1 and any(r["approver_user_id"] == principal.id for r in done):
        return "Final approval must come from someone who has not approved an earlier step"
    if WORKFLOWS[name].financial and submitter == principal.id:
        return "You cannot approve a financial request you submitted"
    return None


def decide(db, principal, name: str, record_id: int, approve: bool, remarks: str | None) -> dict:
    workflow = WORKFLOWS[name]
    item = _lock(db, name, record_id)
    reason = blocker(db, principal, name, item)
    if reason:
        raise HTTPException(403 if item["status"] == "pending" else 409, reason)
    if not approve and not remarks:
        raise HTTPException(422, "Give a reason for rejecting")
    steps = steps_for(db, name)
    done, _ = progress(db, name, record_id)
    index = len(done)
    decision = "approved" if approve else "rejected"
    insert(db, "approval_records", resource_type=name, resource_id=record_id, step_order=index + 1,
           approver_user_id=principal.id, decision=decision, decided_at=now(), remarks=remarks)
    mirror = {"leave": ("leave_approvals", "application_id"), "increment": ("increment_approvals", "proposal_id")}
    if name in mirror:
        table, key = mirror[name]
        insert(db, table, employee_id=item["employee_id"], approver_user_id=principal.id, decision=decision,
               decided_at=now(), remarks=remarks, **{key: record_id})
    final = not approve or index == len(steps) - 1
    if not approve:
        update(db, workflow.table, record_id, status="rejected")
        if name == "salary":
            update(db, workflow.table, record_id, approval_status="rejected")
    elif final:
        update(db, workflow.table, record_id, status="approved")
        if workflow.on_approve:
            workflow.on_approve(db, _lock(db, name, record_id), principal)
    else:
        _notify_next(db, name, item, index + 1)
    if final and item.get("employee_id"):
        notify_employee(db, item["employee_id"], f"{workflow.label} {decision}",
                        f"Your {workflow.label.lower()} record #{record_id} was {decision}. {remarks or ''}")
    audit(db, principal, decision, name, record_id, {"step": index + 1, "remarks": remarks})
    return describe(db, principal, name, record_id)


def describe(db, principal, name: str, record_id: int) -> dict:
    item = row(db, WORKFLOWS[name].table, record_id)
    done, _ = progress(db, name, record_id)
    emails = dict(db.execute(select(T["users"].c.id, T["users"].c.email).where(
        T["users"].c.id.in_([r["approver_user_id"] for r in done]))).all()) if done else {}
    steps = []
    for index, (label, capability) in enumerate(steps_for(db, name)):
        record = done[index] if index < len(done) else None
        steps.append({"step": index + 1, "label": label, "capability": capability,
                      "decision": record["decision"] if record else None,
                      "by": emails.get(record["approver_user_id"]) if record else None,
                      "at": record["decided_at"] if record else None,
                      "remarks": record["remarks"] if record else None})
    reason = blocker(db, principal, name, item)
    return {"workflow": name, "id": record_id, "status": item["status"], "steps": steps,
            "can_decide": reason is None, "reason": reason}

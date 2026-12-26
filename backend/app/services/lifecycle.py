"""Eligibility lists, retirement tracking and the scheduled notification scan."""

from datetime import timedelta
from decimal import Decimal

from sqlalchemy import func, select

from app.core.security import now
from app.models import T
from app.services.common import add_months, current_salary, insert, money, service_years, today, update
from app.services.notify import notify, notify_employee, users_with
from app.utils.settings import get_setting


def _active_staff(db):
    e = T["employees"]
    return db.execute(select(e).where(e.c.is_active.is_(True))).mappings().all()


def _last_appraisal(db, employee_id: int):
    a = T["employee_appraisals"]
    return db.scalar(select(a.c.overall_score).where(a.c.employee_id == employee_id, a.c.status == "approved")
                     .order_by(a.c.id.desc()).limit(1))


def increment_amount(policy, basic: Decimal) -> Decimal:
    """No universal percentage: the amount always comes from the policy."""
    method, value = policy["calculation_method"], Decimal(str(policy["calculation_value"] or 0))
    if method == "percentage" or method == "performance":
        return money(basic * value / 100)
    if method == "pay_matrix":
        higher = sorted(Decimal(str(v)) for v in policy["pay_matrix"] or [] if Decimal(str(v)) > basic)
        return money(higher[0] - basic) if higher else money(0)
    return money(value)


def increment_eligibility(db, policy) -> list[dict]:
    table, results = T["increment_eligibility"], []
    for employee in _active_staff(db):
        if policy["employment_category"] and employee["employment_category"] != policy["employment_category"]:
            continue
        salary = current_salary(db, employee["id"])
        r = T["salary_revisions"]
        last = db.scalar(select(func.max(r.c.effective_date)).where(r.c.employee_id == employee["id"])) or employee["joining_date"]
        due = add_months(last, policy["service_months_required"] or 12) if last else None
        reasons = []
        if not salary:
            reasons.append("no approved salary")
        if not due:
            reasons.append("joining date not recorded")
        elif due > today():
            reasons.append(f"due on {due}")
        if employee["employment_status"] != "active":
            reasons.append(f"service status is {employee['employment_status']}")
        d = T["employee_disciplinary_records"]
        if db.execute(select(d.c.id).where(d.c.employee_id == employee["id"], d.c.affects_increment.is_(True),
                                           d.c.status != "closed")).first():
            reasons.append("disciplinary restriction")
        minimum = policy["minimum_appraisal_score"]
        if minimum and (_last_appraisal(db, employee["id"]) or 0) < minimum:
            reasons.append("appraisal score below minimum or missing")
        status = "ineligible" if reasons else "eligible"
        found = db.execute(select(table.c.id, table.c.eligibility_status).where(
            table.c.employee_id == employee["id"], table.c.policy_id == policy["id"], table.c.status == "active")).first()
        values = dict(eligible_on=due or today(), eligibility_status=status, reason="; ".join(reasons))
        if found:
            update(db, "increment_eligibility", found.id, **values)
            record_id = found.id
        else:
            record_id = insert(db, "increment_eligibility", employee_id=employee["id"], policy_id=policy["id"], **values)
        if status == "eligible" and (not found or found.eligibility_status != "eligible"):
            for user_id in users_with(db, "approve.hr"):
                notify(db, user_id, "Increment eligibility", f"{employee['employee_number']} is due an increment.", f"increment:{record_id}")
        results.append({"eligibility_id": record_id, "employee_id": employee["id"], **values,
                        "proposed_amount": increment_amount(policy, money(salary["basic_salary"])) if salary else None})
    return results


def propose_increments(db, policy) -> int:
    """Draft proposals for every eligible employee without an open one."""
    proposals, count = T["increment_proposals"], 0
    for item in increment_eligibility(db, policy):
        if item["eligibility_status"] != "eligible" or not item["proposed_amount"]:
            continue
        if db.execute(select(proposals.c.id).where(proposals.c.employee_id == item["employee_id"],
                                                   proposals.c.status.in_(["draft", "pending"]))).first():
            continue
        insert(db, "increment_proposals", employee_id=item["employee_id"], eligibility_id=item["eligibility_id"],
               policy_id=policy["id"], proposed_amount=item["proposed_amount"], effective_date=today(),
               reason=policy["name"], status="draft")
        count += 1
    return count


def promotion_eligibility(db, policy) -> list[dict]:
    table, results = T["promotion_eligibility"], []
    for employee in _active_staff(db):
        if policy["from_designation_id"] and employee["designation_id"] != policy["from_designation_id"]:
            continue
        if employee["designation_id"] == policy["to_designation_id"]:
            continue
        h = T["designation_history"]
        since = db.scalar(select(func.max(h.c.start_date)).where(h.c.employee_id == employee["id"], h.c.end_date.is_(None))) or employee["joining_date"]
        reasons = []
        if not since or service_years(since, today()) < Decimal(str(policy["service_years_required"])):
            reasons.append(f"needs {policy['service_years_required']:.1f} years in the current post")
        if policy["required_qualification"]:
            q = T["employee_qualifications"]
            if not db.execute(select(q.c.id).where(q.c.employee_id == employee["id"], q.c.verification_status == "verified",
                                                   q.c.qualification.ilike(f"%{policy['required_qualification']}%"))).first():
                reasons.append(f"verified {policy['required_qualification']} required")
        minimum = policy["minimum_appraisal_score"]
        if minimum and (_last_appraisal(db, employee["id"]) or 0) < minimum:
            reasons.append("appraisal score below minimum or missing")
        if policy["minimum_publications"]:
            p = T["employee_publications"]
            count = db.scalar(select(func.count()).select_from(p).where(p.c.employee_id == employee["id"], p.c.verification_status == "verified"))
            if count < policy["minimum_publications"]:
                reasons.append(f"{policy['minimum_publications']} verified publications required")
        d = T["employee_disciplinary_records"]
        if db.execute(select(d.c.id).where(d.c.employee_id == employee["id"], d.c.status != "closed")).first():
            reasons.append("disciplinary clearance pending")
        status = "ineligible" if reasons else "eligible"
        found = db.execute(select(table.c.id, table.c.eligibility_status).where(
            table.c.employee_id == employee["id"], table.c.policy_id == policy["id"], table.c.status == "active")).first()
        values = dict(eligible_on=today(), eligibility_status=status, verification_notes="; ".join(reasons))
        if found:
            update(db, "promotion_eligibility", found.id, **values)
            record_id = found.id
        else:
            record_id = insert(db, "promotion_eligibility", employee_id=employee["id"], policy_id=policy["id"], **values)
        if status == "eligible" and (not found or found.eligibility_status != "eligible"):
            for user_id in users_with(db, "approve.hr"):
                notify(db, user_id, "Promotion eligibility", f"{employee['employee_number']} meets {policy['name']}.", f"promotion:{record_id}")
        results.append({"eligibility_id": record_id, "employee_id": employee["id"], **values})
    return results


def refresh_retirement(db) -> int:
    ages, table = get_setting(db, "retirement_age"), T["retirement_eligibility"]
    p, count = T["persons"], 0
    for employee in _active_staff(db):
        born = db.scalar(select(p.c.date_of_birth).where(p.c.id == employee["person_id"]))
        if not born:
            continue
        age = int(ages.get(employee["designation"], ages.get(employee["employment_category"], ages.get("default", 60))))
        retires = add_months(born, age * 12)
        years = service_years(employee["joining_date"], retires)
        status = "due" if retires <= today() else (
            "approaching" if retires <= add_months(today(), int(get_setting(db, "retirement_notice_months"))) else "upcoming")
        values = dict(expected_retirement_date=retires, retirement_age=age, service_commencement_date=employee["joining_date"],
                      qualifying_service_years=years, status=status,
                      pension_eligible=years >= Decimal(str(get_setting(db, "pension_min_service_years"))))
        found = db.scalar(select(table.c.id).where(table.c.employee_id == employee["id"]))
        if found:
            update(db, "retirement_eligibility", found, **values)
        else:
            insert(db, "retirement_eligibility", employee_id=employee["id"], **values)
        if status in ("approaching", "due"):
            key = f"retirement:{employee['id']}:{retires}"
            notify_employee(db, employee["id"], "Retirement approaching", f"Your expected retirement date is {retires}.", key)
            for user_id in users_with(db, "approve.hr"):
                notify(db, user_id, "Retirement approaching", f"{employee['employee_number']} retires on {retires}.", key)
        count += 1
    return count


def scan_notifications(db) -> int:
    """Time-based notices. Safe to run repeatedly: each notice is sent once."""
    n = T["notifications"]
    before = db.scalar(select(func.count()).select_from(n))
    hr = users_with(db, "approve.hr")
    soon = lambda days: today() + timedelta(days=int(days))

    def tell_hr(title, body, key):
        for user_id in hr:
            notify(db, user_id, title, body, key)

    pr, c, rn, ir, a = (T[x] for x in ("probation_records", "employment_contracts", "recruitment_notifications", "interview_records", "employee_attendance"))
    for r in db.execute(select(pr).where(pr.c.review_status == "ongoing", pr.c.end_date <= soon(get_setting(db, "probation_notice_days")))).mappings():
        tell_hr("Probation completion due", f"Probation record #{r['id']} ends {r['end_date']}.", f"probation:{r['id']}")
    for r in db.execute(select(c).where(c.c.status == "active", c.c.end_date.between(today(), soon(get_setting(db, "contract_notice_days"))))).mappings():
        tell_hr("Contract expiry", f"Contract {r['contract_number']} ends {r['end_date']}.", f"contract:{r['id']}")
        notify_employee(db, r["employee_id"], "Contract expiry", f"Your contract ends {r['end_date']}.", f"contract:{r['id']}")
    for r in db.execute(select(rn).where(rn.c.status == "published", rn.c.closes_at.between(today(), soon(7)))).mappings():
        tell_hr("Recruitment deadline", f"{r['reference_number']} closes {r['closes_at']}.", f"deadline:{r['id']}")
    for r in db.execute(select(ir).where(ir.c.scheduled_at.between(now(), now() + timedelta(days=3)))).mappings():
        tell_hr("Interview scheduled", f"Interview #{r['id']} at {r['scheduled_at']}.", f"interview:{r['id']}")
    for r in db.execute(select(a).where(a.c.attendance_date >= soon(-7), (a.c.late_minutes > 30) | (a.c.status == "absent"))).mappings():
        notify_employee(db, r["employee_id"], "Attendance irregularity", f"Check your attendance for {r['attendance_date']}.", f"attendance:{r['id']}")
    d = T["person_documents"]
    have = set(db.scalars(select(d.c.person_id).distinct()))
    for employee in _active_staff(db):
        if employee["person_id"] not in have:
            notify_employee(db, employee["id"], "Missing documents", "No personal documents are on file for you.", f"documents:{employee['id']}")
    p = T["pension_records"]
    for r in db.execute(select(p).where(p.c.status == "pending")).mappings():
        for user_id in users_with(db, "approve.finance"):
            notify(db, user_id, "Pension documentation", f"Pension {r['pension_reference']} is pending.", f"pension:{r['id']}")
    from app.workflows.engine import WORKFLOWS
    for name, workflow in WORKFLOWS.items():
        t = T[workflow.table]
        pending = db.scalar(select(func.count()).select_from(t).where(t.c.status == "pending"))
        if pending:
            tell_hr("Pending approvals", f"{pending} {workflow.label.lower()} request(s) are awaiting approval.", f"pending:{name}:{today()}")
    refresh_retirement(db)
    return db.scalar(select(func.count()).select_from(n)) - before

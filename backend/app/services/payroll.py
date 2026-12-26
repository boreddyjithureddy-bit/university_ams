"""Monthly payroll calculation from approved salary, components and employee entries."""

from calendar import monthrange
from datetime import date
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select

from app.models import T
from app.services.common import current_salary, insert, money, row, update


def component_amount(component, basic: Decimal, gross: Decimal) -> Decimal:
    method, value = component["calculation_method"], Decimal(str(component["value"]))
    if method == "fixed":
        return money(value)
    if method == "percent_of_basic":
        return money(basic * value / 100)
    if method == "percent_of_gross":
        return money(gross * value / 100)
    # slab: monthly marginal slabs [{"up_to": 25000, "rate": 0}, {"rate": 10}]
    total, floor = Decimal(0), Decimal(0)
    for slab in component["slabs"] or []:
        ceiling = Decimal(str(slab["up_to"])) if slab.get("up_to") is not None else None
        top = gross if ceiling is None else min(gross, ceiling)
        if top > floor:
            total += (top - floor) * Decimal(str(slab["rate"])) / 100
        if ceiling is None or gross <= ceiling:
            break
        floor = ceiling
    return money(total)


def _active(db, table: str, employee_id: int, start: date, end: date) -> list:
    t = T[table]
    return db.execute(select(t).where(
        t.c.employee_id == employee_id, t.c.effective_from <= end,
        (t.c.effective_until.is_(None)) | (t.c.effective_until >= start))).mappings().all()


def calculate(db, payroll_id: int) -> dict:
    """(Re)calculate every line of a draft payroll."""
    run = row(db, "payroll", payroll_id, "Payroll", lock=True)
    if run["status"] not in ("draft", "rejected"):
        raise HTTPException(409, "Only a draft payroll can be recalculated")
    year, month = run["payroll_year"], run["payroll_month"]
    start, end = date(year, month, 1), date(year, month, monthrange(year, month)[1])
    details, arrears_t, e = T["payroll_details"], T["salary_arrears"], T["employees"]
    db.execute(arrears_t.update().where(arrears_t.c.payroll_id == payroll_id).values(payroll_id=None))
    db.execute(details.delete().where(details.c.payroll_id == payroll_id))
    staff = db.execute(select(e).where(e.c.is_active.is_(True), (e.c.joining_date.is_(None)) | (e.c.joining_date <= end))).mappings().all()
    included, skipped, total = 0, [], Decimal(0)
    for employee in staff:
        salary = current_salary(db, employee["id"], end)
        if salary is None:
            skipped.append(employee["employee_number"])
            continue
        monthly_basic = money(salary["basic_salary"])
        joined = employee["joining_date"]
        days = (end - max(start, joined or start)).days + 1
        factor = Decimal(days) / Decimal(end.day)
        basic = money(monthly_basic * factor)
        earnings, deductions, tax, pension = {}, {}, {}, {}
        components = []
        if salary["salary_structure_id"]:
            c = T["salary_components"]
            components = db.execute(select(c).where(c.c.salary_structure_id == salary["salary_structure_id"])
                                    .order_by(c.c.id)).mappings().all()
        for component in (c for c in components if c["component_type"] == "earning" and c["calculation_method"] != "percent_of_gross"):
            amount = component_amount(component, basic, basic)
            earnings[component["name"]] = money(amount * factor) if component["calculation_method"] == "fixed" else amount
        for entry in _active(db, "employee_allowances", employee["id"], start, end):
            earnings[entry["allowance_type"]] = earnings.get(entry["allowance_type"], 0) + money(entry["amount"])
        for component in (c for c in components if c["component_type"] == "earning" and c["calculation_method"] == "percent_of_gross"):
            earnings[component["name"]] = component_amount(component, basic, basic + sum(earnings.values()))
        allowances = money(sum(earnings.values()))
        o = T["overtime_records"]
        overtime = money(sum((r or 0) for r in db.scalars(select(o.c.approved_amount).where(
            o.c.employee_id == employee["id"], o.c.status == "approved", o.c.work_date.between(start, end)))))
        pending = db.execute(select(arrears_t.c.id, arrears_t.c.amount).where(
            arrears_t.c.employee_id == employee["id"], arrears_t.c.status == "pending", arrears_t.c.payroll_id.is_(None))).all()
        arrears = money(sum(a.amount for a in pending))
        bonus = money(earnings.pop("Bonus", 0))
        allowances -= bonus
        gross = basic + allowances + overtime + arrears + bonus
        # Unpaid absence recorded in attendance is deducted day for day.
        a = T["employee_attendance"]
        absent = sum(1 if s == "absent" else 0.5 for s in db.scalars(select(a.c.status).where(
            a.c.employee_id == employee["id"], a.c.attendance_date.between(start, end), a.c.status.in_(["absent", "half_day"]))))
        if absent:
            deductions["Loss of pay"] = money(monthly_basic / end.day * Decimal(str(absent)))
        buckets = {"deduction": deductions, "tax": tax, "pension": pension}
        for component in (c for c in components if c["component_type"] in buckets):
            buckets[component["component_type"]][component["name"]] = component_amount(component, basic, gross)
        for entry in _active(db, "employee_deductions", employee["id"], start, end):
            deductions[entry["deduction_type"]] = deductions.get(entry["deduction_type"], 0) + money(entry["amount"])
        tax_total, pension_total = money(sum(tax.values())), money(sum(pension.values()))
        deducted = money(sum(deductions.values())) + tax_total + pension_total
        net = gross - deducted
        if net < 0:
            raise HTTPException(409, f"Deductions exceed pay for {employee['employee_number']}")
        breakdown = {name: {k: str(v) for k, v in group.items()} for name, group in
                     (("earnings", earnings), ("deductions", deductions), ("tax", tax), ("pension", pension))}
        insert(db, "payroll_details", payroll_id=payroll_id, employee_id=employee["id"], basic_pay=basic,
               allowances=allowances, overtime=overtime, arrears=arrears, bonus=bonus, deductions=deducted, tax=tax_total,
               pension_contribution=pension_total, gross_pay=gross, net_pay=net, breakdown=breakdown)
        for item in pending:
            update(db, "salary_arrears", item.id, payroll_id=payroll_id)
        included += 1
        total += net
    return {"payroll_id": payroll_id, "employees": included, "total_net": total, "skipped_without_salary": skipped}

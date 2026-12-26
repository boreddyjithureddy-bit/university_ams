from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from secrets import token_hex

from fastapi import HTTPException
from sqlalchemy import select

from app.models import T


def money(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def today() -> date:
    return date.today()


def reference(prefix: str) -> str:
    return f"{prefix}-{today():%Y%m%d}-{token_hex(3).upper()}"


def row(db, table: str, record_id: int | None, label: str | None = None, lock: bool = False) -> dict:
    t = T[table]
    query = select(t).where(t.c.id == record_id)
    if lock:
        query = query.with_for_update()
    found = db.execute(query).mappings().first()
    if found is None:
        raise HTTPException(404, f"{label or table.replace('_', ' ').title()} not found")
    return dict(found)


def insert(db, table: str, **values) -> int:
    return db.execute(T[table].insert().values(**values)).inserted_primary_key[0]


def update(db, table: str, record_id: int, **values) -> None:
    t = T[table]
    db.execute(t.update().where(t.c.id == record_id).values(**values))


def history(db, employee_id: int, event: str, effective: date, ref: str | None = None, details: str | None = None):
    insert(db, "employee_service_history", employee_id=employee_id, event_type=event,
           effective_date=effective, reference=ref, details=details)


def service_years(start: date | None, end: date) -> Decimal:
    if not start or end <= start:
        return Decimal("0.00")
    return money(Decimal((end - start).days) / Decimal("365.25"))


def add_months(start: date, months: int) -> date:
    year, month = divmod(start.month - 1 + months, 12)
    year, month = start.year + year, month + 1
    days = [31, 29 if year % 4 == 0 and (year % 100 or year % 400 == 0) else 28,
            31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return date(year, month, min(start.day, days[month - 1]))


def current_salary(db, employee_id: int, on: date | None = None) -> dict | None:
    s, on = T["employee_salary"], on or today()
    found = db.execute(
        select(s).where(s.c.employee_id == employee_id, s.c.approval_status == "approved", s.c.effective_from <= on,
                        (s.c.effective_until.is_(None)) | (s.c.effective_until >= on))
        .order_by(s.c.effective_from.desc(), s.c.id.desc())
    ).mappings().first()
    return dict(found) if found else None


def working_days(db, start: date, end: date, campus_id: int | None, off_days: list) -> list[date]:
    h = T["holiday_calendar"]
    holidays = {d for d, campus in db.execute(select(h.c.holiday_date, h.c.campus_id)
                                              .where(h.c.holiday_date.between(start, end)))
                if campus is None or campus == campus_id}
    days = (start + timedelta(n) for n in range((end - start).days + 1))
    return [d for d in days if d.weekday() not in off_days and d not in holidays]


def deactivate_employee(db, employee_id: int, status: str) -> None:
    """Close active access while keeping every service record."""
    update(db, "employees", employee_id, employment_status=status, is_active=False)
    u, s = T["users"], T["user_sessions"]
    user_ids = list(db.scalars(select(u.c.id).where(u.c.employee_id == employee_id)))
    if user_ids:
        db.execute(u.update().where(u.c.id.in_(user_ids)).values(is_active=False))
        db.execute(s.delete().where(s.c.user_id.in_(user_ids)))

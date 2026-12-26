"""Configurable university policies, stored in system_settings."""

import json

from sqlalchemy import select

from app.models import T

DEFAULTS = {
    "work_start_time": ("09:30", "string", "Late arrival is counted after this time"),
    "work_end_time": ("17:30", "string", "Early departure is counted before this time"),
    "standard_work_minutes": (480, "number", "Minutes beyond this count as overtime"),
    "weekly_off_days": ([6], "json", "0=Monday ... 6=Sunday"),
    "retirement_age": ({"default": 60, "Professor": 65, "Associate Professor": 65, "Assistant Professor": 62}, "json", "Retirement age by designation or employment category"),
    "retirement_notice_months": (12, "number", "Advance notice before retirement"),
    "gratuity_days_per_year": (15, "number", "Days of basic pay per qualifying year (confirm against service rules)"),
    "gratuity_month_days": (26, "number", "Days used to derive a daily rate"),
    "gratuity_min_service_years": (5, "number", "Minimum service for gratuity"),
    "gratuity_cap": (2000000, "number", "Maximum gratuity payable"),
    "pension_min_service_years": (10, "number", "Minimum service for pension"),
    "leave_encashment_max_days": (300, "number", "Maximum encashable earned leave days"),
    "leave_encashment_type": ("Earned leave", "string", "Leave type that can be encashed"),
    "probation_notice_days": (30, "number", "Notice before probation ends"),
    "contract_notice_days": (60, "number", "Notice before contract expiry"),
    "overtime_hourly_rate": (0, "number", "Rate applied when overtime has no approved amount"),
    "university_name": ("University", "string", "Name printed on reports and salary slips"),
}


def get_setting(db, key: str):
    table = T["system_settings"]
    row = db.execute(select(table).where(table.c.setting_key == key)).mappings().first()
    if row is None or row["setting_value"] is None:
        return DEFAULTS.get(key, (None,))[0]
    value, kind = row["setting_value"], row["value_type"]
    if kind == "number":
        number = float(value)
        return int(number) if number.is_integer() else number
    return json.loads(value) if kind == "json" else value

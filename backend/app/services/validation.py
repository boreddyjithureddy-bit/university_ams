"""Typed input models generated from the table definitions, plus cross-field rules."""

from datetime import date, datetime, time
from decimal import Decimal
from functools import lru_cache

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, EmailStr, Field, create_model
from sqlalchemy import JSON, Boolean, Date, DateTime, Integer, Numeric, Time, func, select

from app.models import T
from app.services.registry import SYSTEM_BY_TABLE, SYSTEM_COLUMNS, Resource, choices


def writable_columns(resource: Resource) -> list:
    hidden = SYSTEM_COLUMNS | SYSTEM_BY_TABLE.get(resource.name, set())
    if resource.workflow:
        hidden = hidden | {"status"}
    return [c for c in resource.table.columns if c.name not in hidden]


def column_kind(column) -> str:
    kind = column.type
    if isinstance(kind, Boolean):
        return "boolean"
    if isinstance(kind, DateTime):
        return "datetime"
    if isinstance(kind, Date):
        return "date"
    if isinstance(kind, Time):
        return "time"
    if isinstance(kind, Integer):
        return "integer"
    if isinstance(kind, Numeric):
        return "number"
    if isinstance(kind, JSON):
        return "json"
    if getattr(kind, "length", None):
        return "email" if "email" in column.name else "string"
    return "text"


def _python_type(table_name: str, column):
    kind = column_kind(column)
    simple = {"boolean": bool, "datetime": datetime, "date": date, "time": time, "integer": int, "json": dict | list}
    if kind in simple:
        return simple[kind], {}
    if kind == "number":
        return Decimal, {"ge": 0, "max_digits": column.type.precision, "decimal_places": column.type.scale}
    options = choices(table_name, column.name)
    rules = {"max_length": getattr(column.type, "length", None) or 10000}
    if options:
        rules["pattern"] = "^(" + "|".join(o.replace(" ", r"\ ").replace("-", r"\-") for o in options) + ")$"
    if not column.nullable:
        rules["min_length"] = 1
    return (EmailStr if kind == "email" else str), rules


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


@lru_cache(maxsize=None)
def input_model(resource: Resource, partial: bool) -> type[BaseModel]:
    fields = {}
    for column in writable_columns(resource):
        python_type, rules = _python_type(resource.name, column)
        required = not column.nullable and column.default is None and not partial
        if required:
            fields[column.name] = (python_type, Field(..., **rules))
        else:
            fields[column.name] = (python_type | None, Field(None, **rules))
    name = "".join(part.title() for part in resource.name.split("_")) + ("Update" if partial else "Create")
    return create_model(name, __base__=_Strict, **fields)


ORDERED_DATES = [
    ("start_date", "end_date"), ("opens_at", "closes_at"), ("effective_date", "expiry_date"),
    ("effective_from", "effective_until"), ("valid_from", "valid_until"), ("issued_at", "expires_at"),
    ("from_date", "to_date"), ("starts_at", "ends_at"), ("assigned_at", "due_date"),
    ("card_issue_date", "card_expiry_date"),
]


def check_record(db, resource: Resource, record: dict, record_id: int | None) -> None:
    """Rules spanning several fields or rows. `record` is the complete row after the change."""
    table = resource.table

    def fail(message: str):
        raise HTTPException(422, message)

    for first, second in ORDERED_DATES:
        if record.get(first) and record.get(second) and record[second] < record[first]:
            fail(f"{second.replace('_', ' ')} cannot be before {first.replace('_', ' ')}")
    for column in table.columns:
        generated = column.primary_key or column.server_default is not None or column.default is not None
        if not column.nullable and not generated and column.name in record and record[column.name] is None:
            fail(f"{column.name.replace('_', ' ')} is required")
    name = resource.name
    if record.get("date_of_birth") and record["date_of_birth"] >= date.today():
        fail("Date of birth must be in the past")
    if record.get("completion_year") and not 1940 <= record["completion_year"] <= date.today().year + 1:
        fail("Year of completion is out of range")
    if record.get("completion_percent") is not None and not 0 <= record["completion_percent"] <= 100:
        fail("Completion percentage must be between 0 and 100")
    if name == "employee_nominees":
        others = select(func.coalesce(func.sum(table.c.share_percent), 0)).where(
            table.c.employee_id == record["employee_id"], table.c.id != (record_id or 0),
            table.c.nominee_type == record.get("nominee_type"))
        if Decimal(str(db.scalar(others))) + Decimal(str(record["share_percent"])) > 100:
            fail("Nominee shares for this employee exceed 100%")
    if name in ("employees", "reporting_relationships"):
        subject = record_id if name == "employees" else record.get("employee_id")
        manager = record.get("reporting_employee_id" if name == "employees" else "reports_to_employee_id")
        e, seen = T["employees"], set()
        while manager and manager not in seen:
            if manager == subject:
                fail("Reporting relationship would create a loop")
            seen.add(manager)
            manager = db.scalar(select(e.c.reporting_employee_id).where(e.c.id == manager))
    if name == "organizational_units" and record_id:
        parent, seen = record.get("parent_id"), set()
        while parent and parent not in seen:
            if parent == record_id:
                fail("A unit cannot sit under itself")
            seen.add(parent)
            parent = db.scalar(select(table.c.parent_id).where(table.c.id == parent))
    if name == "appraisal_scores" and record.get("score") is not None and record["score"] > 100:
        fail("Scores are out of 100")

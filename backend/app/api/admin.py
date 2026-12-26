"""User accounts and access levels."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.auth import issue_reset, revoke_sessions, security_row
from app.api.deps import Principal, require
from app.db.session import get_db
from app.models import T
from app.services.accounts import check_assignable, create_user, role_ids
from app.services.common import insert, row, update
from app.services.records import labels_for
from app.utils.audit import audit

router = APIRouter(prefix="/api/admin", tags=["Permissions"])


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: str
    employee_id: int | None = None
    roles: list[str] = Field(min_length=1)


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_active: bool | None = None
    employee_id: int | None = None
    unlock: bool = False


class RoleGrant(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: str
    expires_at: datetime | None = None
    reason: str | None = None


def _other(principal: Principal, user_id: int):
    if principal.id == user_id:
        raise HTTPException(403, "You cannot change your own access")


@router.get("/roles")
def roles(_: Principal = Depends(require("permissions.read")), db: Session = Depends(get_db)):
    r, rp, p = T["roles"], T["role_permissions"], T["permissions"]
    result = []
    for role in db.execute(select(r).order_by(r.c.id)).mappings():
        grants = db.execute(select(p.c.code, rp.c.scope).join(rp, rp.c.permission_id == p.c.id).where(rp.c.role_id == role["id"])).all()
        result.append({"name": role["name"], "scope": role["scope"], "description": role["description"],
                       "permissions": {code: scope for code, scope in sorted(grants)}})
    return result


@router.get("/users")
def users(q: str | None = None, limit: int = Query(100, le=500), offset: int = 0,
          _: Principal = Depends(require("permissions.read")), db: Session = Depends(get_db)):
    u, ur, r, sec = T["users"], T["user_roles"], T["roles"], T["account_security"]
    statement = select(u.c.id, u.c.email, u.c.employee_id, u.c.is_active, u.c.created_at)
    if q:
        statement = statement.where(u.c.email.ilike(f"%{q}%"))
    total = db.scalar(select(func.count()).select_from(statement.subquery()))
    items = [dict(x) for x in db.execute(statement.order_by(u.c.id).limit(limit).offset(offset)).mappings()]
    ids = [x["id"] for x in items]
    assigned = db.execute(select(ur.c.user_id, r.c.name, ur.c.expires_at).join(r, r.c.id == ur.c.role_id).where(ur.c.user_id.in_(ids))).all()
    locks = dict(db.execute(select(sec.c.user_id, sec.c.locked_until).where(sec.c.user_id.in_(ids))).all())
    names = labels_for(db, "employees", {x["employee_id"] for x in items})
    for item in items:
        item["roles"] = [{"name": n, "expires_at": e} for uid, n, e in assigned if uid == item["id"]]
        item["employee"] = names.get(item["employee_id"])
        item["locked_until"] = locks.get(item["id"])
    return {"total": total, "items": items}


@router.post("/users", status_code=201)
def add_user(payload: UserCreate, principal: Principal = Depends(require("permissions.create")), db: Session = Depends(get_db)):
    check_assignable(principal, db, payload.roles)
    user_id = create_user(db, payload.email, payload.password, payload.roles, payload.employee_id)
    audit(db, principal, "create", "users", user_id, {"roles": payload.roles})
    db.commit()
    return {"id": user_id}


@router.patch("/users/{user_id}")
def edit_user(user_id: int, payload: UserUpdate, principal: Principal = Depends(require("permissions.update")), db: Session = Depends(get_db)):
    _other(principal, user_id)
    row(db, "users", user_id, "User")
    changes = payload.model_dump(exclude_unset=True, exclude={"unlock"})
    if changes:
        update(db, "users", user_id, **changes)
    if payload.is_active is False:
        revoke_sessions(db, user_id)
    if payload.unlock:
        update(db, "account_security", security_row(db, user_id)["id"], locked_until=None, failed_login_count=0)
    audit(db, principal, "update", "users", user_id, payload.model_dump(exclude_unset=True))
    db.commit()
    return {"id": user_id}


@router.post("/users/{user_id}/roles", status_code=201)
def grant(user_id: int, payload: RoleGrant, principal: Principal = Depends(require("permissions.assign")), db: Session = Depends(get_db)):
    """Permanent, temporary (with expiry) or emergency access; the reason is audited."""
    _other(principal, user_id)
    row(db, "users", user_id, "User")
    check_assignable(principal, db, [payload.role])
    if payload.expires_at and not payload.reason:
        raise HTTPException(422, "Give a reason for temporary or emergency access")
    role_id, ur = role_ids(db, [payload.role])[0], T["user_roles"]
    db.execute(ur.delete().where(ur.c.user_id == user_id, ur.c.role_id == role_id))
    insert(db, "user_roles", user_id=user_id, role_id=role_id,
           expires_at=payload.expires_at.replace(tzinfo=None) if payload.expires_at else None, reason=payload.reason)
    audit(db, principal, "assign", "users", user_id, payload.model_dump())
    db.commit()
    return {"id": user_id}


@router.delete("/users/{user_id}/roles/{role}", status_code=204, response_class=Response)
def revoke(user_id: int, role: str, principal: Principal = Depends(require("permissions.revoke")), db: Session = Depends(get_db)):
    _other(principal, user_id)
    ur = T["user_roles"]
    db.execute(ur.delete().where(ur.c.user_id == user_id, ur.c.role_id == role_ids(db, [role])[0]))
    audit(db, principal, "revoke", "users", user_id, {"role": role})
    db.commit()


@router.post("/users/{user_id}/reset-link")
def reset_link(user_id: int, principal: Principal = Depends(require("permissions.update")), db: Session = Depends(get_db)):
    _other(principal, user_id)
    user = row(db, "users", user_id, "User")
    r, ur = T["roles"], T["user_roles"]
    check_assignable(principal, db, list(db.scalars(select(r.c.name).join(ur, ur.c.role_id == r.c.id).where(ur.c.user_id == user["id"]))))
    link = issue_reset(db, user_id)
    audit(db, principal, "password_reset_issued", "users", user_id)
    db.commit()
    return {"link": link, "expires_in_minutes": 60}

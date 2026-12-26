from fastapi import HTTPException
from sqlalchemy import select

from app.core.security import check_password_strength, hash_password
from app.models import T
from app.services.common import insert


def role_ids(db, names: list[str]) -> list[int]:
    t = T["roles"]
    found = dict(db.execute(select(t.c.name, t.c.id).where(t.c.name.in_(names))).all())
    missing = set(names) - set(found)
    if missing:
        raise HTTPException(422, f"Unknown role: {', '.join(sorted(missing))}")
    return [found[name] for name in names]


def check_assignable(principal, db, names: list[str]):
    """Nobody can hand out more than they hold."""
    rp, p, r = T["role_permissions"], T["permissions"], T["roles"]
    needed = set(db.scalars(select(p.c.code).join(rp, rp.c.permission_id == p.c.id)
                            .join(r, r.c.id == rp.c.role_id).where(r.c.name.in_(names), rp.c.scope != "self")))
    if needed - set(principal.grants):
        raise HTTPException(403, "You cannot assign a role with more authority than your own")


def create_user(db, email: str, password: str, roles: list[str], employee_id: int | None, must_change: bool = True) -> int:
    try:
        check_password_strength(password)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    users = T["users"]
    if db.execute(select(users.c.id).where(users.c.email == email)).first():
        raise HTTPException(409, "An account with this email already exists")
    if employee_id and db.execute(select(users.c.id).where(users.c.employee_id == employee_id)).first():
        raise HTTPException(409, "This employee already has a login")
    user_id = insert(db, "users", email=email, password_hash=hash_password(password), employee_id=employee_id,
                     must_change_password=must_change)
    for role_id in role_ids(db, roles):
        insert(db, "user_roles", user_id=user_id, role_id=role_id)
    return user_id

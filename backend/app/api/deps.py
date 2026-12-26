from dataclasses import dataclass, field

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token, now, token_hash
from app.db.session import get_db
from app.models import T, Employee, Role, User

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class Principal:
    """The authenticated user with effective permissions and the data scope of each."""

    user: User
    grants: dict[str, str] = field(default_factory=dict)  # permission -> widest scope
    roles: list[str] = field(default_factory=list)
    employee: Employee | None = None
    ip: str | None = None
    session_id: int | None = None

    @property
    def id(self) -> int:
        return self.user.id

    @property
    def employee_id(self) -> int | None:
        return self.employee.id if self.employee else None

    @property
    def department_id(self) -> int | None:
        return self.employee.department_id if self.employee else None

    def can(self, code: str) -> bool:
        return code in self.grants

    def scope(self, code: str) -> str | None:
        return self.grants.get(code)

    def require(self, code: str) -> str:
        if code not in self.grants:
            raise HTTPException(403, f"Permission denied: {code} is required")
        return self.grants[code]


_RANK = {"self": 0, "department": 1, "faculty": 2, "all": 3}


def build_principal(db: Session, user: User) -> Principal:
    principal = Principal(user=user)
    ur, rp, p = T["user_roles"], T["role_permissions"], T["permissions"]
    active = db.execute(select(ur.c.role_id, ur.c.expires_at).where(ur.c.user_id == user.id)).all()
    role_ids = [r.role_id for r in active if r.expires_at is None or r.expires_at > now()]
    principal.roles = list(db.scalars(select(Role.name).where(Role.id.in_(role_ids)).order_by(Role.name)))
    for code, scope in db.execute(select(p.c.code, rp.c.scope).join(rp, rp.c.permission_id == p.c.id)
                                  .where(rp.c.role_id.in_(role_ids))):
        current = principal.grants.get(code)
        if current is None or _RANK[scope] > _RANK[current]:
            principal.grants[code] = scope
    # Temporary delegated powers
    d = T["delegation_of_powers"]
    today = now().date()
    for row in db.execute(select(d).where(d.c.delegate_user_id == user.id, d.c.status == "active",
                                          d.c.starts_at <= today, d.c.ends_at >= today)).mappings():
        if row["permission_code"]:
            principal.grants[row["permission_code"]] = row["scope"] if row["scope"] in _RANK else "department"
    if user.employee_id:
        principal.employee = db.get(Employee, user.employee_id)
    return principal


def get_principal(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Principal:
    if credentials is None:
        raise HTTPException(401, "Authentication required")
    claims = decode_access_token(credentials.credentials)
    if not claims or "jti" not in claims:
        raise HTTPException(401, "Invalid or expired token")
    s = T["user_sessions"]
    session = db.execute(select(s).where(s.c.token_hash == token_hash(claims["jti"]))).mappings().first()
    if session is None or session["revoked_at"] is not None or session["expires_at"] < now():
        raise HTTPException(401, "Session ended. Sign in again")
    user = db.get(User, session["user_id"])
    if user is None or not user.is_active:
        raise HTTPException(401, "Account is inactive or unavailable")
    principal = build_principal(db, user)
    principal.ip = request.client.host if request.client else None
    principal.session_id = session["id"]
    return principal


def require(code: str):
    def dependency(principal: Principal = Depends(get_principal)) -> Principal:
        principal.require(code)
        return principal

    return dependency

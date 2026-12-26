"""Sign-in, sessions, account security and password recovery."""

import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import Principal, get_principal
from app.core.config import settings
from app.core.security import (
    check_password_strength, create_access_token, hash_password, new_totp_secret, now, token_hash, verify_password,
    verify_totp,
)
from app.db.session import get_db
from app.models import T, User
from app.services.common import row, update
from app.services.notify import send_email
from app.utils.audit import audit

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
DUMMY_HASH = hash_password(secrets.token_urlsafe(24))


class Login(BaseModel):
    email: str
    password: str
    otp: str | None = None


class Password(BaseModel):
    current_password: str
    new_password: str


class Code(BaseModel):
    code: str


class Forgot(BaseModel):
    email: str


class Reset(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str
    new_password: str


def security_row(db: Session, user_id: int) -> dict:
    t = T["account_security"]
    found = db.execute(select(t).where(t.c.user_id == user_id)).mappings().first()
    if found:
        return dict(found)
    db.execute(t.insert().values(user_id=user_id))
    return dict(db.execute(select(t).where(t.c.user_id == user_id)).mappings().first())


def set_password(db: Session, user_id: int, password: str, must_change: bool = False):
    try:
        check_password_strength(password)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    update(db, "users", user_id, password_hash=hash_password(password), must_change_password=must_change)
    security = security_row(db, user_id)
    update(db, "account_security", security["id"], password_changed_at=now(), failed_login_count=0,
           locked_until=None, reset_token_hash=None, reset_expires_at=None)


def revoke_sessions(db: Session, user_id: int, keep: int | None = None):
    s = T["user_sessions"]
    db.execute(s.update().where(s.c.user_id == user_id, s.c.revoked_at.is_(None), s.c.id != (keep or 0)).values(revoked_at=now()))


def issue_reset(db: Session, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    security = security_row(db, user_id)
    update(db, "account_security", security["id"], reset_token_hash=token_hash(token), reset_expires_at=now() + timedelta(hours=1))
    return f"{settings.public_url.rstrip('/')}/pages/login.html?reset={token}"


@router.post("/token")
def login(payload: Login, request: Request, db: Session = Depends(get_db)):
    ip, agent = request.client.host if request.client else None, request.headers.get("user-agent", "")[:512]
    user = db.scalar(select(User).where(User.email == payload.email.strip()))
    security = security_row(db, user.id) if user else None

    def refuse(status: int, message: str, detail: str):
        db.execute(T["login_history"].insert().values(user_id=user.id if user else None, email=payload.email[:254],
                                                      occurred_at=now(), success=False, ip_address=ip, user_agent=agent, detail=detail))
        db.commit()
        raise HTTPException(status, message)

    if security and security["locked_until"] and security["locked_until"] > now():
        refuse(423, "Account locked after repeated failures. Try again later", "locked")
    valid = verify_password(payload.password, user.password_hash if user else DUMMY_HASH)
    if not user or not user.is_active or not valid:
        if security:
            failures = security["failed_login_count"] + 1
            locked = failures >= settings.max_failed_logins
            update(db, "account_security", security["id"], failed_login_count=0 if locked else failures,
                   locked_until=now() + timedelta(minutes=settings.lockout_minutes) if locked else None)
        refuse(401, "Incorrect email or password", "bad credentials")
    if security["mfa_enabled"]:
        if not payload.otp:
            raise HTTPException(401, "Enter the code from your authenticator app")
        if not verify_totp(security["mfa_secret_encrypted"], payload.otp):
            failures = security["failed_login_count"] + 1
            locked = failures >= settings.max_failed_logins
            update(db, "account_security", security["id"], failed_login_count=0 if locked else failures,
                   locked_until=now() + timedelta(minutes=settings.lockout_minutes) if locked else None)
            refuse(401, "Incorrect authenticator code", "bad otp")
    token, jti, expires = create_access_token(str(user.id))
    db.execute(T["user_sessions"].insert().values(user_id=user.id, token_hash=token_hash(jti), expires_at=expires, ip_address=ip, user_agent=agent))
    db.execute(T["login_history"].insert().values(user_id=user.id, email=user.email, occurred_at=now(), success=True, ip_address=ip, user_agent=agent))
    update(db, "account_security", security["id"], failed_login_count=0, locked_until=None)
    db.commit()
    return {"access_token": token, "token_type": "bearer", "expires_at": expires, "must_change_password": user.must_change_password}


@router.get("/me")
def me(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    return {"id": principal.id, "email": principal.user.email, "roles": principal.roles,
            "permissions": sorted(principal.grants), "scopes": principal.grants, "employee_id": principal.employee_id,
            "must_change_password": principal.user.must_change_password,
            "mfa_enabled": security_row(db, principal.id)["mfa_enabled"]}


@router.post("/logout", status_code=204, response_class=Response)
def logout(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    update(db, "user_sessions", principal.session_id, revoked_at=now())
    db.commit()


@router.get("/sessions")
def sessions(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    s = T["user_sessions"]
    rows = db.execute(select(s.c.id, s.c.ip_address, s.c.user_agent, s.c.created_at, s.c.expires_at)
                      .where(s.c.user_id == principal.id, s.c.revoked_at.is_(None), s.c.expires_at > now())
                      .order_by(s.c.id.desc())).mappings().all()
    return [{**r, "current": r["id"] == principal.session_id} for r in rows]


@router.delete("/sessions/{session_id}", status_code=204, response_class=Response)
def end_session(session_id: int, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    session = row(db, "user_sessions", session_id, "Session")
    if session["user_id"] != principal.id:
        raise HTTPException(404, "Session not found")
    update(db, "user_sessions", session_id, revoked_at=now())
    db.commit()


@router.post("/password", status_code=204, response_class=Response)
def change_password(payload: Password, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    if not verify_password(payload.current_password, principal.user.password_hash):
        raise HTTPException(403, "Current password is incorrect")
    set_password(db, principal.id, payload.new_password)
    revoke_sessions(db, principal.id, keep=principal.session_id)
    audit(db, principal, "password_change", "users", principal.id)
    db.commit()


@router.post("/forgot-password")
def forgot(payload: Forgot, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.strip(), User.is_active.is_(True)))
    if user:
        security = security_row(db, user.id)
        recent = security["reset_expires_at"] and security["reset_expires_at"] > now() + timedelta(minutes=55)
        if not recent and settings.smtp_host:
            send_email(user.email, "Password reset", f"Reset your password within one hour: {issue_reset(db, user.id)}")
            db.commit()
    message = "If the account exists, a reset link has been emailed." if settings.smtp_host else \
        "Email is not configured. Ask an administrator for a password reset link."
    return {"message": message}


@router.post("/reset-password", status_code=204, response_class=Response)
def reset(payload: Reset, db: Session = Depends(get_db)):
    t = T["account_security"]
    found = db.execute(select(t).where(t.c.reset_token_hash == token_hash(payload.token))).mappings().first()
    if not found or found["reset_expires_at"] < now():
        raise HTTPException(400, "This reset link is invalid or has expired")
    set_password(db, found["user_id"], payload.new_password)
    revoke_sessions(db, found["user_id"])
    db.commit()


@router.post("/mfa/setup")
def mfa_setup(principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    security = security_row(db, principal.id)
    if security["mfa_enabled"]:
        raise HTTPException(409, "Two-step sign-in is already on")
    secret = new_totp_secret()
    update(db, "account_security", security["id"], mfa_secret_encrypted=secret)
    db.commit()
    return {"secret": secret, "otpauth_url": f"otpauth://totp/{settings.app_name}:{principal.user.email}?secret={secret}&issuer={settings.app_name}".replace(" ", "%20")}


@router.post("/mfa/{action}")
def mfa_toggle(action: str, payload: Code, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    if action not in ("enable", "disable"):
        raise HTTPException(404, "Unknown action")
    security = security_row(db, principal.id)
    if not security["mfa_secret_encrypted"] or not verify_totp(security["mfa_secret_encrypted"], payload.code):
        raise HTTPException(422, "Incorrect authenticator code")
    enabled = action == "enable"
    update(db, "account_security", security["id"], mfa_enabled=enabled,
           mfa_secret_encrypted=security["mfa_secret_encrypted"] if enabled else None)
    audit(db, principal, f"mfa_{action}", "users", principal.id)
    db.commit()
    return {"mfa_enabled": enabled}

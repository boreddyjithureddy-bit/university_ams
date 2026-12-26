"""In-app notifications, mirrored to email when SMTP is configured."""

import logging
import smtplib
from email.message import EmailMessage

from sqlalchemy import select

from app.core.config import settings
from app.core.security import now
from app.models import T

log = logging.getLogger("ams.notify")


def send_email(to: str, subject: str, body: str) -> bool:
    if not settings.smtp_host or not settings.smtp_from:
        return False
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = settings.smtp_from, to, subject
    message.set_content(body)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            smtp.starttls()
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password or "")
            smtp.send_message(message)
        return True
    except (OSError, smtplib.SMTPException):
        log.exception("Email delivery failed")
        return False


def notify(db, user_id: int, title: str, body: str, dedupe: str | None = None) -> bool:
    table = T["notifications"]
    if dedupe and db.execute(select(table.c.id).where(table.c.user_id == user_id, table.c.dedupe_key == dedupe)).first():
        return False
    email = db.scalar(select(T["users"].c.email).where(T["users"].c.id == user_id))
    emailed = now() if email and send_email(email, title, body) else None
    db.execute(table.insert().values(user_id=user_id, title=title[:200], body=body, dedupe_key=dedupe, emailed_at=emailed))
    return True


def notify_employee(db, employee_id: int, title: str, body: str, dedupe: str | None = None) -> None:
    users = T["users"]
    for user_id in db.scalars(select(users.c.id).where(users.c.employee_id == employee_id, users.c.is_active.is_(True))):
        notify(db, user_id, title, body, dedupe)


def users_with(db, permission: str, department_id: int | None = None) -> list[int]:
    """Active users holding `permission`; department/faculty-scoped holders must match the department."""
    u, ur, rp, p, e, d = (T[n] for n in ("users", "user_roles", "role_permissions", "permissions", "employees", "departments"))
    rows = db.execute(
        select(u.c.id, rp.c.scope, e.c.department_id)
        .join(ur, ur.c.user_id == u.c.id).join(rp, rp.c.role_id == ur.c.role_id)
        .join(p, p.c.id == rp.c.permission_id).outerjoin(e, e.c.id == u.c.employee_id)
        .where(p.c.code == permission, u.c.is_active.is_(True))
    ).all()
    faculty_of = dict(db.execute(select(d.c.id, d.c.faculty_id)).all())
    result = set()
    for user_id, scope, own_department in rows:
        if (scope == "all"
                or (scope == "department" and department_id and own_department == department_id)
                or (scope == "faculty" and department_id and own_department
                    and faculty_of.get(own_department) == faculty_of.get(department_id))):
            result.add(user_id)
    return sorted(result)

import json

from app.core.security import now
from app.models import T


def audit(db, principal, action: str, resource: str, resource_id=None, details=None) -> None:
    """Record who did what, in both the change audit and the access audit trails."""
    actor = principal.id if principal else None
    db.execute(T["audit_logs"].insert().values(
        actor_user_id=actor, action=action, resource_type=resource,
        resource_id=None if resource_id is None else str(resource_id),
        details=json.dumps(details, default=str) if details else None))
    db.execute(T["access_audit_logs"].insert().values(
        actor_user_id=actor, action=action, resource_type=resource,
        resource_id=None if resource_id is None else str(resource_id),
        occurred_at=now(), ip_address=principal.ip if principal else None))

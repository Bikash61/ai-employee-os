from sqlalchemy.orm import Session

from .models import AuditEvent, Employee, User


def record(db: Session, actor: User | Employee | None, action: str, entity: object, **detail) -> None:
    """Add an audit event to the caller's transaction, so the change and its record commit together."""
    kind = "user" if isinstance(actor, User) else "agent" if isinstance(actor, Employee) else "system"
    db.add(AuditEvent(
        actor_type=kind, actor_id=getattr(actor, "id", None), actor_name=getattr(actor, "name", "System"),
        action=action, entity_type=entity.__tablename__, entity_id=str(entity.id), detail=detail))

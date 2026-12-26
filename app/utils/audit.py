from flask import request
from flask_login import current_user
from app import db
from app.models.audit_log import AuditLog


def log(event: str, project_id=None, actor_id=None, **detail):
    """Write one audit record. Safe to call from any request context."""
    try:
        actor = actor_id
        if actor is None and current_user and current_user.is_authenticated:
            actor = current_user.id

        entry = AuditLog(
            event=event,
            actor_id=actor,
            actor_ip=request.remote_addr,
            project_id=project_id,
        )
        entry.set_detail(**detail)
        db.session.add(entry)
        db.session.commit()
    except Exception:
        db.session.rollback()

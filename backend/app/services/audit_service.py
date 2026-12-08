import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.system import AuditLog


class AuditService:
    """Service for recording and querying security and administrative audit events."""

    SENSITIVE_KEYS = {"password", "password_hash", "otp", "otp_hash", "token", "secret", "authorization"}

    @classmethod
    def _sanitize_data(cls, data: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if not data or not isinstance(data, dict):
            return data
        sanitized = {}
        for k, v in data.items():
            if any(s in k.lower() for s in cls.SENSITIVE_KEYS):
                sanitized[k] = "[REDACTED]"
            elif isinstance(v, dict):
                sanitized[k] = cls._sanitize_data(v)
            else:
                sanitized[k] = v
        return sanitized

    @classmethod
    def log(
        cls,
        db: Session,
        actor_id: Optional[uuid.UUID],
        actor_role: str,
        action: str,
        entity_name: str,
        entity_id: uuid.UUID,
        changes: Optional[Dict[str, Any]] = None,
        commit: bool = True,
    ) -> AuditLog:
        """Records a new audit log entry with secret redaction."""
        sanitized_changes = cls._sanitize_data(changes)
        audit_entry = AuditLog(
            id=uuid.uuid4(),
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            entity_name=entity_name,
            entity_id=entity_id,
            changes=sanitized_changes,
            created_at=datetime.now(timezone.utc),
        )
        db.add(audit_entry)
        if commit:
            db.commit()
            db.refresh(audit_entry)
        return audit_entry

    @classmethod
    def get_logs(
        cls,
        db: Session,
        entity_name: Optional[str] = None,
        actor_id: Optional[uuid.UUID] = None,
        action: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[AuditLog]:
        """Queries audit logs in deterministic reverse chronological order."""
        stmt = select(AuditLog)
        if entity_name:
            stmt = stmt.where(AuditLog.entity_name == entity_name)
        if actor_id:
            stmt = stmt.where(AuditLog.actor_id == actor_id)
        if action:
            stmt = stmt.where(AuditLog.action == action)

        stmt = stmt.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).offset(offset).limit(limit)
        return list(db.execute(stmt).scalars().all())


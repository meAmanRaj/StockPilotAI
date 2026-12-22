from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models.activity_log import ActivityLog


def record_activity(
    db: Session,
    workspace_id: int,
    user_id: Optional[int],
    action: str,
    entity_type: str,
    entity_id: Optional[int],
    summary: str,
    details: Optional[Dict[str, Any]] = None,
) -> ActivityLog:
    """Append an ActivityLog record to the current database transaction."""
    log = ActivityLog(
        workspace_id=workspace_id,
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        summary=summary,
        details=details,
    )
    db.add(log)
    return log

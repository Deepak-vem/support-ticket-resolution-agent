from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db import get_db
from app.models import AuditEvent

router = APIRouter(prefix="/admin")


@router.get("/users")
def list_users() -> list[dict]:
    raise HTTPException(status_code=501, detail="Admin user provider is not configured")


@router.get("/audit")
def list_audit(
    limit: int = 100,
    offset: int = 0,
    action: str | None = None,
    entity_type: str | None = None,
    db: Session = Depends(get_db),
) -> list[dict]:
    safe_limit = max(1, min(limit, 500))
    safe_offset = max(0, offset)

    stmt = select(AuditEvent)
    if action:
        stmt = stmt.where(AuditEvent.action == action)
    if entity_type:
        stmt = stmt.where(AuditEvent.entity_type == entity_type)

    stmt = stmt.order_by(desc(AuditEvent.created_at)).offset(safe_offset).limit(safe_limit)
    events = list(db.scalars(stmt).all())

    return [
        {
            "id": event.id,
            "org_id": event.org_id,
            "user_id": event.user_id,
            "action": event.action,
            "entity_type": event.entity_type,
            "entity_id": event.entity_id,
            "metadata_json": event.metadata_json,
            "created_at": event.created_at,
        }
        for event in events
    ]


@router.get("/runtime-config")
def runtime_config() -> dict:
    return {
        "azure_openai_chat_deployment": settings.azure_openai_chat_deployment,
        "azure_openai_embedding_deployment": settings.azure_openai_embedding_deployment,
        "azure_openai_api_version": settings.azure_openai_api_version,
        "chroma_host": settings.chroma_host,
        "chroma_port": settings.chroma_port,
        "kb_storage_path": settings.kb_storage_path,
    }

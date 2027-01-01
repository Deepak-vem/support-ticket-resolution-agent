from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, HTTPException, File, UploadFile, Header
from sqlalchemy.orm import Session

from app.db import get_db
from app import crud
from app.schemas import TicketCreate, TicketOut, TicketDetail, MessageCreate, MessageOut, TicketUpdate, SuggestionOut, AttachmentOut
from app.core.config import settings
from app.services.kb_ingestion import KBIngestionService
from app.services.zendesk_ingestion import ZendeskIngestionService

router = APIRouter(prefix="/tickets")


@router.post("", response_model=TicketOut)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)) -> TicketOut:
    ticket = crud.create_ticket(db, payload)
    crud.add_audit_event(db, action="ticket_created", entity_type="ticket", entity_id=ticket.id)
    return ticket


@router.get("", response_model=list[TicketOut])
def list_tickets(db: Session = Depends(get_db)) -> list[TicketOut]:
    return crud.list_tickets(db)


@router.get("/{ticket_id}", response_model=TicketDetail)
def get_ticket(ticket_id: str, db: Session = Depends(get_db)) -> TicketDetail:
    ticket = crud.get_ticket(db, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@router.delete("/{ticket_id}")
def delete_ticket(ticket_id: str, db: Session = Depends(get_db)) -> dict:
    ticket = crud.get_ticket(db, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    db.delete(ticket)
    db.commit()
    crud.add_audit_event(db, action="ticket_deleted", entity_type="ticket", entity_id=ticket_id)
    return {"deleted": True, "ticket_id": ticket_id}


@router.post("/{ticket_id}/messages", response_model=MessageOut)
def add_message(ticket_id: str, payload: MessageCreate, db: Session = Depends(get_db)) -> MessageOut:
    if not crud.get_ticket(db, ticket_id):
        raise HTTPException(status_code=404, detail="Ticket not found")
    message = crud.add_message(db, ticket_id, payload)
    crud.add_audit_event(db, action="ticket_message_added", entity_type="ticket", entity_id=ticket_id)
    return message


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(ticket_id: str, payload: TicketUpdate, db: Session = Depends(get_db)) -> TicketOut:
    ticket = crud.get_ticket(db, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if payload.status is not None:
        ticket.status = payload.status
    if payload.priority is not None:
        ticket.priority = payload.priority
    if payload.tags is not None:
        ticket.tags = {"items": payload.tags}
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    crud.add_audit_event(db, action="ticket_updated", entity_type="ticket", entity_id=ticket.id)
    return ticket


@router.get("/{ticket_id}/suggestions", response_model=list[SuggestionOut])
def list_ticket_suggestions(ticket_id: str, db: Session = Depends(get_db)) -> list[SuggestionOut]:
    if not crud.get_ticket(db, ticket_id):
        raise HTTPException(status_code=404, detail="Ticket not found")
    return crud.list_suggestions_for_ticket(db, ticket_id)


@router.post("/{ticket_id}/attachments", response_model=AttachmentOut)
async def upload_attachment(ticket_id: str, file: UploadFile = File(...), db: Session = Depends(get_db)) -> AttachmentOut:
    ticket = crud.get_ticket(db, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    attachment_root = Path(settings.kb_storage_path) / "ticket_attachments"
    attachment_root.mkdir(parents=True, exist_ok=True)
    safe_filename = Path(file.filename or "attachment").name
    path = attachment_root / f"{uuid.uuid4()}_{safe_filename}"
    content = await file.read()
    path.write_bytes(content)

    extracted_text: str | None = None
    try:
        extracted_text = KBIngestionService().extract_text(str(path))
    except Exception:
        extracted_text = None

    attachment = crud.add_attachment(
        db,
        ticket_id=ticket_id,
        filename=safe_filename,
        mime_type=file.content_type,
        size=len(content),
        storage_path=str(path),
        extracted_text=extracted_text,
        org_id=ticket.org_id,
    )
    crud.add_audit_event(db, action="ticket_attachment_uploaded", entity_type="ticket", entity_id=ticket_id)
    return attachment


@router.post("/ingest/zendesk", response_model=TicketOut)
def ingest_zendesk_ticket(
    payload: dict,
    db: Session = Depends(get_db),
    x_zendesk_token: str | None = Header(default=None),
) -> TicketOut:
    expected_token = settings.zendesk_webhook_token
    if expected_token and x_zendesk_token != expected_token:
        raise HTTPException(status_code=401, detail="Invalid Zendesk webhook token")

    mapped = ZendeskIngestionService().map_webhook_to_ticket(payload)
    ticket = crud.create_ticket(db, mapped)

    priority = payload.get("priority")
    if isinstance(priority, str) and priority:
        ticket.priority = priority.upper()
        db.add(ticket)
        db.commit()
        db.refresh(ticket)

    crud.add_audit_event(db, action="zendesk_ticket_ingested", entity_type="ticket", entity_id=ticket.id)
    return ticket

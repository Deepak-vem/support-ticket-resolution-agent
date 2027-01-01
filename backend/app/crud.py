from sqlalchemy import select, desc
from sqlalchemy.orm import Session

from app.models import Ticket, TicketMessage, TicketAttachment, AISuggestion, AISuggestionVersion, KBDocument, AuditEvent
from app.schemas import TicketCreate, MessageCreate
from app.core.tenant import resolve_org_id


def create_ticket(db: Session, payload: TicketCreate, org_id: str | None = None) -> Ticket:
    org_id = resolve_org_id(org_id)
    ticket = Ticket(
        org_id=org_id,
        subject=payload.subject,
        status="NEW",
        priority="MEDIUM",
        tags={"items": payload.tags},
        metadata_json={"customer": payload.customer.model_dump() if payload.customer else {}},
    )
    db.add(ticket)
    db.flush()

    message = TicketMessage(
        org_id=org_id,
        ticket_id=ticket.id,
        sender_type="CUSTOMER",
        body_text=payload.initial_message,
    )
    db.add(message)
    db.commit()
    db.refresh(ticket)
    return ticket


def list_tickets(db: Session, org_id: str | None = None) -> list[Ticket]:
    org_id = resolve_org_id(org_id)
    stmt = select(Ticket).where(Ticket.org_id == org_id).order_by(desc(Ticket.updated_at))
    return list(db.scalars(stmt).all())


def get_ticket(db: Session, ticket_id: str, org_id: str | None = None) -> Ticket | None:
    org_id = resolve_org_id(org_id)
    stmt = select(Ticket).where(Ticket.id == ticket_id, Ticket.org_id == org_id)
    return db.scalar(stmt)


def add_message(db: Session, ticket_id: str, payload: MessageCreate, org_id: str | None = None) -> TicketMessage:
    org_id = resolve_org_id(org_id)
    message = TicketMessage(org_id=org_id, ticket_id=ticket_id, sender_type=payload.sender_type, body_text=payload.body_text)
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def add_attachment(
    db: Session,
    ticket_id: str,
    filename: str,
    mime_type: str | None,
    size: int,
    storage_path: str,
    extracted_text: str | None,
    org_id: str | None = None,
) -> TicketAttachment:
    org_id = resolve_org_id(org_id)
    attachment = TicketAttachment(
        org_id=org_id,
        ticket_id=ticket_id,
        filename=filename,
        mime_type=mime_type,
        size=size,
        storage_path=storage_path,
        extracted_text=extracted_text,
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment


def create_suggestion(db: Session, ticket_id: str, org_id: str | None = None, **kwargs) -> AISuggestion:
    org_id = resolve_org_id(org_id)
    suggestion = AISuggestion(org_id=org_id, ticket_id=ticket_id, **kwargs)
    db.add(suggestion)
    db.flush()
    version = AISuggestionVersion(
        suggestion_id=suggestion.id,
        version_number=1,
        reply_text=suggestion.reply_text,
        solution_text=suggestion.solution_text,
        changes_summary="Initial AI draft",
    )
    db.add(version)
    db.commit()
    db.refresh(suggestion)
    return suggestion


def get_suggestion(db: Session, suggestion_id: str, org_id: str | None = None) -> AISuggestion | None:
    org_id = resolve_org_id(org_id)
    stmt = select(AISuggestion).where(AISuggestion.id == suggestion_id, AISuggestion.org_id == org_id)
    return db.scalar(stmt)


def list_suggestions_for_ticket(db: Session, ticket_id: str, org_id: str | None = None) -> list[AISuggestion]:
    org_id = resolve_org_id(org_id)
    stmt = (
        select(AISuggestion)
        .where(AISuggestion.ticket_id == ticket_id, AISuggestion.org_id == org_id)
        .order_by(desc(AISuggestion.created_at))
    )
    return list(db.scalars(stmt).all())


def add_suggestion_version(
    db: Session,
    suggestion: AISuggestion,
    reply_text: str | None,
    solution_text: str | None,
    changes_summary: str | None,
    editor_user_id: str | None = None,
) -> AISuggestion:
    next_version = len(suggestion.versions) + 1
    version = AISuggestionVersion(
        suggestion_id=suggestion.id,
        version_number=next_version,
        editor_user_id=editor_user_id,
        reply_text=reply_text,
        solution_text=solution_text,
        changes_summary=changes_summary,
    )
    if reply_text is not None:
        suggestion.reply_text = reply_text
    if solution_text is not None:
        suggestion.solution_text = solution_text
    db.add(version)
    db.add(suggestion)
    db.commit()
    db.refresh(suggestion)
    return suggestion


def apply_suggestion_to_ticket(
    db: Session,
    ticket: Ticket,
    *,
    category: str | None,
    sentiment: str | None,
    priority: str | None,
) -> Ticket:
    if category:
        ticket.category = category
    if sentiment:
        ticket.sentiment = sentiment
    if priority:
        ticket.priority = priority.upper()
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def create_kb_document(db: Session, title: str, filename: str, storage_path: str, tags: list[str], org_id: str | None = None) -> KBDocument:
    org_id = resolve_org_id(org_id)
    doc = KBDocument(org_id=org_id, title=title, filename=filename, storage_path=storage_path, tags={"items": tags})
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def list_kb_documents(db: Session, org_id: str | None = None) -> list[KBDocument]:
    org_id = resolve_org_id(org_id)
    stmt = select(KBDocument).where(KBDocument.org_id == org_id).order_by(desc(KBDocument.updated_at))
    return list(db.scalars(stmt).all())


def get_kb_document(db: Session, doc_id: str, org_id: str | None = None) -> KBDocument | None:
    org_id = resolve_org_id(org_id)
    stmt = select(KBDocument).where(KBDocument.id == doc_id, KBDocument.org_id == org_id)
    return db.scalar(stmt)


def update_kb_status(db: Session, doc: KBDocument, status: str, error_message: str | None = None) -> None:
    doc.ingestion_status = status
    doc.error_message = error_message
    db.add(doc)
    db.commit()


def add_audit_event(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: str,
    org_id: str | None = None,
    user_id: str | None = None,
    metadata_json: dict | None = None,
) -> None:
    org_id = resolve_org_id(org_id)
    event = AuditEvent(
        org_id=org_id,
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata_json=metadata_json or {},
    )
    db.add(event)
    db.commit()

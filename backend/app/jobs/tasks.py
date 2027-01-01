from app.db import SessionLocal
from app import crud
from app.services.kb_ingestion import KBIngestionService
from app.services.orchestrator import TicketAIOrchestrator


def ingest_kb_document_task(doc_id: str, org_id: str | None = None) -> None:
    db = SessionLocal()
    try:
        doc = crud.get_kb_document(db, doc_id, org_id=org_id)
        if not doc:
            return
        crud.update_kb_status(db, doc, "INDEXING")
        ingestor = KBIngestionService()
        ingestor.ingest_document(doc_id=doc.id, org_id=doc.org_id, title=doc.title, file_path=doc.storage_path)
        crud.update_kb_status(db, doc, "INDEXED")
        crud.add_audit_event(db, action="kb_document_indexed", entity_type="kb_document", entity_id=doc.id, org_id=org_id)
    except Exception as exc:
        doc = crud.get_kb_document(db, doc_id, org_id=org_id)
        if doc:
            crud.update_kb_status(db, doc, "FAILED", str(exc))
    finally:
        db.close()


def generate_suggestion_task(ticket_id: str, tone: str = "professional", include_kb: bool = True, org_id: str | None = None) -> str | None:
    db = SessionLocal()
    try:
        ticket = crud.get_ticket(db, ticket_id, org_id=org_id)
        if not ticket:
            return None
        orchestrator = TicketAIOrchestrator()
        suggestion = orchestrator.generate_suggestion(db=db, ticket=ticket, tone=tone, include_kb=include_kb)
        crud.add_audit_event(db, action="suggestion_generated", entity_type="suggestion", entity_id=suggestion.id, org_id=org_id)
        return suggestion.id
    finally:
        db.close()

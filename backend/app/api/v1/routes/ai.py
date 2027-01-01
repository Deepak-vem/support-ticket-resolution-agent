from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app import crud
from app.schemas import SuggestionCreate, SuggestionOut, SuggestionDraftUpdate
from app.services.orchestrator import TicketAIOrchestrator

router = APIRouter(prefix="/ai")


@router.post("/suggestions")
def create_suggestion(payload: SuggestionCreate, db: Session = Depends(get_db)) -> dict:
    ticket = crud.get_ticket(db, payload.ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    orchestrator = TicketAIOrchestrator()
    suggestion = orchestrator.generate_suggestion(db=db, ticket=ticket, tone=payload.tone, include_kb=payload.include_kb)
    audit_action = "suggestion_failed" if suggestion.status == "FAILED" else "suggestion_generated"
    crud.add_audit_event(db, action=audit_action, entity_type="suggestion", entity_id=suggestion.id, org_id=ticket.org_id)
    return {"suggestion_id": suggestion.id, "status": suggestion.status}


@router.get("/suggestions/{suggestion_id}", response_model=SuggestionOut)
def get_suggestion(suggestion_id: str, db: Session = Depends(get_db)) -> SuggestionOut:
    suggestion = crud.get_suggestion(db, suggestion_id)
    if not suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")
    return suggestion


@router.patch("/suggestions/{suggestion_id}/draft", response_model=SuggestionOut)
def update_draft(suggestion_id: str, payload: SuggestionDraftUpdate, db: Session = Depends(get_db)) -> SuggestionOut:
    suggestion = crud.get_suggestion(db, suggestion_id)
    if not suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")

    updated = crud.add_suggestion_version(
        db,
        suggestion,
        reply_text=payload.reply_text,
        solution_text=payload.solution_text,
        changes_summary=payload.changes_summary,
        editor_user_id="human-user",
    )
    updated.status = "IN_REVIEW"
    db.add(updated)
    db.commit()
    db.refresh(updated)
    return updated


@router.post("/suggestions/{suggestion_id}/approve", response_model=SuggestionOut)
def approve_suggestion(suggestion_id: str, db: Session = Depends(get_db)) -> SuggestionOut:
    suggestion = crud.get_suggestion(db, suggestion_id)
    if not suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")
    if suggestion.status == "APPROVED":
        return suggestion
    suggestion.status = "APPROVED"
    db.add(suggestion)
    db.commit()
    db.refresh(suggestion)
    crud.add_audit_event(db, action="suggestion_approved", entity_type="suggestion", entity_id=suggestion_id)
    return suggestion


@router.post("/suggestions/{suggestion_id}/reject", response_model=SuggestionOut)
def reject_suggestion(suggestion_id: str, db: Session = Depends(get_db)) -> SuggestionOut:
    suggestion = crud.get_suggestion(db, suggestion_id)
    if not suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")
    if suggestion.status == "REJECTED":
        return suggestion
    suggestion.status = "REJECTED"
    db.add(suggestion)
    db.commit()
    db.refresh(suggestion)
    crud.add_audit_event(db, action="suggestion_rejected", entity_type="suggestion", entity_id=suggestion_id)
    return suggestion

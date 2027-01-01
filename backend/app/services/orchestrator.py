from sqlalchemy.orm import Session

from app import crud
from app.models import Ticket
from app.services.azure_openai import AzureOpenAIService
from app.services.rag import RAGService


class TicketAIOrchestrator:
    def __init__(self) -> None:
        self.llm = AzureOpenAIService()
        self.rag = RAGService()

    def generate_suggestion(self, db: Session, ticket: Ticket, tone: str = "professional", include_kb: bool = True):
        conversation = "\n".join([f"{m.sender_type}: {m.body_text}" for m in ticket.messages])
        try:
            kb_sources = self.rag.retrieve(conversation, org_id=ticket.org_id, top_k=8) if include_kb else []
            kb_context = "\n\n".join([f"[{item['title']}] {item['snippet']}" for item in kb_sources])

            payload = self.llm.classify_and_draft(ticket_text=conversation, kb_context=kb_context, tone=tone)
            suggestion = crud.create_suggestion(
                db,
                ticket_id=ticket.id,
                org_id=ticket.org_id,
                status="DRAFT",
                category=payload.get("category"),
                subcategory=payload.get("subcategory"),
                sentiment=payload.get("sentiment"),
                priority=payload.get("priority"),
                language=payload.get("language"),
                confidence=payload.get("confidence"),
                rationale_short=payload.get("rationale_short"),
                reply_text=payload.get("reply_text"),
                solution_text=payload.get("solution_text"),
                sources={"items": kb_sources},
                safety_flags={"items": payload.get("safety_flags", [])},
            )
            crud.apply_suggestion_to_ticket(
                db,
                ticket,
                category=payload.get("category"),
                sentiment=payload.get("sentiment"),
                priority=payload.get("priority"),
            )
            return suggestion
        except Exception as exc:
            return crud.create_suggestion(
                db,
                ticket_id=ticket.id,
                org_id=ticket.org_id,
                status="FAILED",
                category=None,
                subcategory=None,
                sentiment=None,
                priority=None,
                language=None,
                confidence=0.0,
                rationale_short="Suggestion generation failed",
                reply_text=None,
                solution_text=None,
                sources={"items": []},
                safety_flags={"items": [f"generation_error:{exc.__class__.__name__}"]},
            )

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class CustomerSchema(BaseModel):
    name: str | None = None
    email: str | None = None


class TicketCreate(BaseModel):
    subject: str
    initial_message: str
    customer: CustomerSchema | None = None
    tags: list[str] = Field(default_factory=list)


class TicketUpdate(BaseModel):
    status: str | None = None
    priority: str | None = None
    tags: list[str] | None = None


class MessageCreate(BaseModel):
    sender_type: str
    body_text: str


class MessageOut(BaseModel):
    id: str
    sender_type: str
    body_text: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AttachmentOut(BaseModel):
    id: str
    filename: str
    mime_type: str | None = None
    size: int
    extracted_text: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TicketOut(BaseModel):
    id: str
    subject: str
    status: str
    priority: str
    category: str | None = None
    sentiment: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TicketDetail(TicketOut):
    messages: list[MessageOut]
    attachments: list[AttachmentOut] = Field(default_factory=list)


class SuggestionCreate(BaseModel):
    ticket_id: str
    tone: str = "professional"
    include_kb: bool = True


class SuggestionDraftUpdate(BaseModel):
    reply_text: str | None = None
    solution_text: str | None = None
    changes_summary: str | None = None


class SuggestionOut(BaseModel):
    id: str
    ticket_id: str
    status: str
    category: str | None = None
    subcategory: str | None = None
    sentiment: str | None = None
    priority: str | None = None
    language: str | None = None
    confidence: float | None = None
    rationale_short: str | None = None
    reply_text: str | None = None
    solution_text: str | None = None
    sources: dict | None = None
    safety_flags: dict | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class KBUploadOut(BaseModel):
    doc_id: str
    ingestion_status: str


class KBDocumentOut(BaseModel):
    id: str
    title: str
    filename: str
    ingestion_status: str
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class KBContentOut(BaseModel):
    doc_id: str
    filename: str
    editable: bool
    content: str | None = None


class KBContentUpdate(BaseModel):
    content: str

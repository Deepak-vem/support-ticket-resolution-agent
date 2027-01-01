from app.schemas import TicketCreate, CustomerSchema


class ZendeskIngestionService:
    def map_webhook_to_ticket(self, payload: dict) -> TicketCreate:
        subject = payload.get("subject") or "Zendesk Ticket"
        description = payload.get("description") or payload.get("comment", {}).get("body") or ""

        requester = payload.get("requester") or {}
        customer = CustomerSchema(
            name=requester.get("name"),
            email=requester.get("email"),
        )

        tags = payload.get("tags") or []
        if not isinstance(tags, list):
            tags = []

        return TicketCreate(
            subject=subject,
            initial_message=description,
            customer=customer,
            tags=tags,
        )

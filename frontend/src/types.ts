export type Ticket = {
  id: string;
  subject: string;
  status: string;
  priority: string;
  category?: string | null;
  sentiment?: string | null;
  created_at: string;
  updated_at: string;
};

export type Message = {
  id: string;
  sender_type: string;
  body_text: string;
  created_at: string;
};

export type TicketDetail = Ticket & {
  messages: Message[];
};

export type Suggestion = {
  id: string;
  ticket_id: string;
  status: string;
  category?: string | null;
  subcategory?: string | null;
  sentiment?: string | null;
  priority?: string | null;
  language?: string | null;
  confidence?: number | null;
  rationale_short?: string | null;
  reply_text?: string | null;
  solution_text?: string | null;
  sources?: { items: Array<{ title?: string; snippet?: string; score?: number; chunk_id?: string }> };
  safety_flags?: { items: string[] };
};

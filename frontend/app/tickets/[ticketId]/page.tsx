import { apiGet } from '@/src/api/client';
import { Suggestion, Ticket, TicketDetail } from '@/src/types';
import TicketDetailClient from '@/src/components/TicketDetailClient';

// Fetches live API data; render per-request instead of at build time.
export const dynamic = 'force-dynamic';

export default async function TicketDetailPage({ params }: { params: { ticketId: string } }) {
  const ticket = await apiGet<TicketDetail>(`/tickets/${params.ticketId}`);
  const tickets = await apiGet<Ticket[]>('/tickets');

  let latestSuggestion: Suggestion | null = null;
  try {
    const allSuggestions = await apiGet<Suggestion[]>(`/tickets/${params.ticketId}/suggestions`);
    latestSuggestion = allSuggestions[0] || null;
  } catch {
    latestSuggestion = null;
  }

  return <TicketDetailClient tickets={tickets} ticket={ticket} initialSuggestion={latestSuggestion} />;
}

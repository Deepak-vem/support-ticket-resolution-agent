import { apiGet } from '@/src/api/client';
import { Ticket } from '@/src/types';
import TicketsClient from '@/src/components/TicketsClient';

// Fetches live API data; render per-request instead of at build time.
export const dynamic = 'force-dynamic';

export default async function TicketsPage() {
  const tickets = await apiGet<Ticket[]>('/tickets');
  return <TicketsClient initialTickets={tickets} />;
}

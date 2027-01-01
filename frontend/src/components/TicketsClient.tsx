"use client";

import Link from 'next/link';
import { useState } from 'react';
import { apiDelete, apiPost } from '@/src/api/client';
import { Ticket } from '@/src/types';

export default function TicketsClient({ initialTickets }: { initialTickets: Ticket[] }) {
  const [tickets, setTickets] = useState(initialTickets);
  const [subject, setSubject] = useState('');
  const [message, setMessage] = useState('');
  const [customerName, setCustomerName] = useState('');
  const [customerEmail, setCustomerEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const emailLooksValid = customerEmail.trim().includes('@') && customerEmail.trim().includes('.');
  const canCreate = !busy && subject.trim() && message.trim() && emailLooksValid;

  const createTicket = async () => {
    if (!canCreate) {
      setError('Provide subject, message, and a valid customer email.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const created = await apiPost<Ticket>('/tickets', {
        subject,
        initial_message: message,
        customer: { name: customerName || null, email: customerEmail },
        tags: [],
      });
      setTickets((prev) => [created, ...prev]);
      setSubject('');
      setMessage('');
      setCustomerName('');
      setCustomerEmail('');
    } catch (err) {
      setError(`Create failed: ${String(err)}`);
    } finally {
      setBusy(false);
    }
  };

  const deleteTicket = async (ticketId: string) => {
    const confirmed = window.confirm('Delete this ticket?');
    if (!confirmed) return;
    setBusy(true);
    setError('');
    try {
      await apiDelete(`/tickets/${ticketId}`);
      setTickets((prev) => prev.filter((ticket) => ticket.id !== ticketId));
    } catch (err) {
      setError(`Delete failed: ${String(err)}`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid">
      <div className="card">
        <h2>New Ticket</h2>
        <div className="row">
          <input className="input" placeholder="Subject" value={subject} onChange={(e) => setSubject(e.target.value)} />
          <input className="input" placeholder="Customer Name" value={customerName} onChange={(e) => setCustomerName(e.target.value)} />
          <input className="input" placeholder="Customer Email" value={customerEmail} onChange={(e) => setCustomerEmail(e.target.value)} />
          <button className="btn" onClick={createTicket} disabled={!canCreate}>Create</button>
        </div>
        <textarea className="textarea" placeholder="Initial customer message" value={message} onChange={(e) => setMessage(e.target.value)} />
      </div>

      <div className="card">
        <h2>Ticket Queue</h2>
        {error && <div className="status-error" style={{ marginBottom: 8 }}>{error}</div>}
        <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Subject</th>
              <th>Status</th>
              <th>Priority</th>
              <th>Category</th>
              <th>Sentiment</th>
              <th>Updated</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {tickets.length === 0 && (
              <tr>
                <td colSpan={7} className="muted">No tickets found. Create one to get started.</td>
              </tr>
            )}
            {tickets.map((ticket) => (
              <tr key={ticket.id}>
                <td><Link href={`/tickets/${ticket.id}`}>{ticket.subject}</Link></td>
                <td><span className="badge">{ticket.status}</span></td>
                <td>{ticket.priority}</td>
                <td>{ticket.category || '-'}</td>
                <td>{ticket.sentiment || '-'}</td>
                <td>{new Date(ticket.updated_at).toLocaleString()}</td>
                <td>
                  <button className="btn secondary" onClick={() => deleteTicket(ticket.id)} disabled={busy}>
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      </div>
    </div>
  );
}

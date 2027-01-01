"use client";

import Link from 'next/link';
import { useState } from 'react';
import { apiGet, apiPatch, apiPost, getApiBaseUrl } from '@/src/api/client';
import { Suggestion, Ticket, TicketDetail } from '@/src/types';

const API_BASE = getApiBaseUrl();

export default function TicketDetailClient({
  tickets,
  ticket,
  initialSuggestion,
}: {
  tickets: Ticket[];
  ticket: TicketDetail;
  initialSuggestion: Suggestion | null;
}) {
  type SuggestionStartResponse = { suggestion_id: string; status: string };
  type TicketUpdateResponse = { status: string };

  const [suggestion, setSuggestion] = useState<Suggestion | null>(initialSuggestion);
  const [ticketStatus, setTicketStatus] = useState(ticket.status);
  const [replyDraft, setReplyDraft] = useState(initialSuggestion?.reply_text || '');
  const [solutionDraft, setSolutionDraft] = useState(initialSuggestion?.solution_text || '');
  const [busy, setBusy] = useState(false);
  const [jobInfo, setJobInfo] = useState<string>('');
  const [actionError, setActionError] = useState<string>('');
  const [attachment, setAttachment] = useState<File | null>(null);

  const generateSuggestion = async () => {
    setBusy(true);
    setActionError('');
    setJobInfo('Generating suggestion...');
    try {
      const result = (await apiPost('/ai/suggestions', {
        ticket_id: ticket.id,
        tone: 'professional',
        include_kb: true,
      })) as SuggestionStartResponse;
      const generated = (await apiGet(`/ai/suggestions/${result.suggestion_id}`)) as Suggestion;
      setSuggestion(generated);
      setReplyDraft(generated.reply_text || '');
      setSolutionDraft(generated.solution_text || '');
      setJobInfo(`Suggestion generated. ID: ${result.suggestion_id}`);
    } catch (err) {
      setActionError(`Generate failed: ${String(err)}`);
    } finally {
      setBusy(false);
    }
  };

  const saveDraft = async () => {
    if (!suggestion) return;
    setBusy(true);
    setActionError('');
    setJobInfo('Saving draft...');
    try {
      const updated = (await apiPatch(`/ai/suggestions/${suggestion.id}/draft`, {
        reply_text: replyDraft,
        solution_text: solutionDraft,
        changes_summary: 'Updated from AI Suggestion Panel',
      })) as Suggestion;
      setSuggestion(updated);
      setJobInfo(`Draft saved. Status: ${updated.status}`);
    } catch (err) {
      setActionError(`Save Draft failed: ${String(err)}`);
    } finally {
      setBusy(false);
    }
  };

  const approve = async () => {
    if (!suggestion) return;
    setBusy(true);
    setActionError('');
    setJobInfo('Approving suggestion...');
    try {
      const updated = (await apiPost(`/ai/suggestions/${suggestion.id}/approve`, {})) as Suggestion;
      setSuggestion(updated);
      setJobInfo(`Suggestion approved. Status: ${updated.status}`);
    } catch (err) {
      setActionError(`Approve failed: ${String(err)}`);
    } finally {
      setBusy(false);
    }
  };

  const markResolved = async () => {
    setBusy(true);
    setActionError('');
    setJobInfo('Marking ticket resolved...');
    try {
      const updated = (await apiPatch(`/tickets/${ticket.id}`, { status: 'RESOLVED' })) as TicketUpdateResponse;
      setTicketStatus(updated.status || 'RESOLVED');
      setJobInfo(`Ticket marked resolved. Status: ${updated.status || 'RESOLVED'}`);
    } catch (err) {
      setActionError(`Mark Resolved failed: ${String(err)}`);
    } finally {
      setBusy(false);
    }
  };

  const uploadAttachment = async () => {
    if (!attachment) return;
    setBusy(true);
    setActionError('');
    setJobInfo('Uploading attachment...');
    try {
      const form = new FormData();
      form.append('file', attachment);
      const res = await fetch(`${API_BASE}/tickets/${ticket.id}/attachments`, { method: 'POST', body: form });
      if (!res.ok) {
        throw new Error(await res.text());
      }
      setJobInfo('Attachment uploaded and parsed. Refresh ticket detail to view extracted content.');
      setAttachment(null);
    } catch (err) {
      setActionError(`Attachment upload failed: ${String(err)}`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="columns-3">
      <div className="card">
        <h3>Queue</h3>
        {tickets.length === 0 && <div className="muted">No tickets in queue.</div>}
        {tickets.map((item) => (
          <div key={item.id} style={{ marginBottom: 8 }}>
            <Link href={`/tickets/${item.id}`}>{item.subject}</Link>
          </div>
        ))}
      </div>

      <div className="card">
        <h3>{ticket.subject}</h3>
        <div className="muted">Status: {ticketStatus} · Priority: {ticket.priority}</div>
        <div style={{ marginTop: 12 }}>
          <div className="row" style={{ marginBottom: 10 }}>
            <input className="input" type="file" onChange={(e) => setAttachment(e.target.files?.[0] || null)} />
            <button className="btn secondary" onClick={uploadAttachment} disabled={!attachment || busy}>Upload Attachment</button>
          </div>
          {ticket.messages.map((msg) => (
            <div key={msg.id} className="card" style={{ marginBottom: 8 }}>
              <div className="muted">{msg.sender_type}</div>
              <div>{msg.body_text}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <h3>AI Suggestion Panel</h3>
        <div className="row" style={{ marginBottom: 10 }}>
          <button className="btn" onClick={generateSuggestion} disabled={busy}>Generate</button>
          <button className="btn secondary" onClick={saveDraft} disabled={!suggestion || busy}>Save Draft</button>
          <button className="btn secondary" onClick={approve} disabled={!suggestion || busy}>Approve</button>
          <button
            className="btn secondary"
            onClick={markResolved}
            disabled={!suggestion || suggestion.status !== 'APPROVED' || busy}
          >
            Mark Resolved
          </button>
        </div>
        {jobInfo && <div className="status-info">{jobInfo}</div>}
        {actionError && <div className="status-error">{actionError}</div>}
        {suggestion ? (
          <>
            <div className="card" style={{ marginTop: 10 }}>
              <strong>Classification</strong>
              <div className="muted">{suggestion.category} / {suggestion.subcategory}</div>
              <div className="muted">Status: {suggestion.status}</div>
              <div className="muted">Priority: {suggestion.priority} · Sentiment: {suggestion.sentiment}</div>
              <div className="muted">Confidence: {suggestion.confidence ?? '-'}</div>
            </div>
            <div style={{ marginTop: 10 }}>
              <div className="muted">Suggested Reply</div>
              <textarea className="textarea" value={replyDraft} onChange={(e) => setReplyDraft(e.target.value)} />
            </div>
            <div style={{ marginTop: 10 }}>
              <div className="muted">Suggested Solution</div>
              <textarea className="textarea" value={solutionDraft} onChange={(e) => setSolutionDraft(e.target.value)} />
            </div>
            <div style={{ marginTop: 10 }}>
              <div className="muted">Sources</div>
              {(suggestion.sources?.items || []).map((source, i) => (
                <div key={`${source.chunk_id || i}`} className="card" style={{ marginBottom: 8 }}>
                  <div><strong>{source.title || 'KB Source'}</strong></div>
                  <div className="muted">{source.snippet}</div>
                </div>
              ))}
            </div>
          </>
        ) : (
          <div className="muted" style={{ marginTop: 12 }}>No suggestion yet. Generate one to start review.</div>
        )}
      </div>
    </div>
  );
}

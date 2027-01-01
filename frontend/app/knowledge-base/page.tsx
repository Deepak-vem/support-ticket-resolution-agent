"use client";

import { useEffect, useState } from 'react';
import { getApiBaseUrl } from '@/src/api/client';

const API = getApiBaseUrl();

type KBDoc = {
  id: string;
  title: string;
  filename: string;
  ingestion_status: string;
  error_message?: string | null;
};

type KBContent = {
  doc_id: string;
  filename: string;
  editable: boolean;
  content: string | null;
};

export default function KnowledgeBasePage() {
  const [docs, setDocs] = useState<KBDoc[]>([]);
  const [docsLoading, setDocsLoading] = useState(false);
  const [docsError, setDocsError] = useState('');
  const [title, setTitle] = useState('');
  const [tags, setTags] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [contentDoc, setContentDoc] = useState<KBContent | null>(null);
  const [contentText, setContentText] = useState('');
  const [contentLoading, setContentLoading] = useState(false);
  const [contentError, setContentError] = useState('');
  const [saving, setSaving] = useState(false);
  const [workingDocId, setWorkingDocId] = useState<string | null>(null);
  const [toast, setToast] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const showToast = (type: 'success' | 'error', message: string) => {
    setToast({ type, message });
    setTimeout(() => setToast(null), 2500);
  };

  const loadDocs = async () => {
    setDocsLoading(true);
    setDocsError('');
    try {
      const res = await fetch(`${API}/kb/documents`, { cache: 'no-store' });
      if (!res.ok) {
        setDocsError(await res.text());
        return;
      }
      const data = await res.json();
      setDocs(data);
    } catch (err) {
      setDocsError(`Failed to load documents: ${String(err)}`);
    } finally {
      setDocsLoading(false);
    }
  };

  useEffect(() => {
    loadDocs();
  }, []);

  const upload = async () => {
    if (!file || !title) return;
    const form = new FormData();
    form.append('title', title);
    form.append('tags', tags);
    form.append('file', file);
    try {
      const res = await fetch(`${API}/kb/documents`, { method: 'POST', body: form });
      if (!res.ok) {
        showToast('error', 'Upload failed');
        return;
      }
      setTitle('');
      setTags('');
      setFile(null);
      await loadDocs();
      showToast('success', 'Document uploaded successfully');
    } catch (err) {
      showToast('error', 'Upload error');
      console.error('Upload error:', err);
    }
  };

  const viewDoc = async (docId: string) => {
    setWorkingDocId(docId);
    setContentLoading(true);
    setContentError('');
    try {
      const res = await fetch(`${API}/kb/documents/${docId}/content`, { cache: 'no-store' });
      if (!res.ok) {
        const message = await res.text();
        setContentError(message);
        showToast('error', 'Unable to view document');
        setContentDoc(null);
        return;
      }
      const data: KBContent = await res.json();
      setContentDoc(data);
      setContentText(data.content || '');
      showToast('success', 'Document loaded');
    } catch (err) {
      setContentError(`Failed to load document content: ${String(err)}`);
      showToast('error', 'Failed to load document content');
      setContentDoc(null);
    } finally {
      setContentLoading(false);
      setWorkingDocId(null);
    }
  };

  const openDoc = async (docId: string) => {
    setWorkingDocId(docId);
    try {
      const precheck = await fetch(`${API}/kb/documents/${docId}/content`, { cache: 'no-store' });
      if (!precheck.ok) {
        showToast('error', 'File is not available to open');
        return;
      }
      const popup = window.open(`${API}/kb/documents/${docId}/file`, '_blank');
      if (!popup) {
        showToast('error', 'Popup blocked. Allow popups and try again.');
        return;
      }
      showToast('success', 'Opening document');
    } catch {
      showToast('error', 'Unable to open document');
    } finally {
      setWorkingDocId(null);
    }
  };

  const deleteDoc = async (docId: string) => {
    const confirmed = window.confirm('Delete this KB document?');
    if (!confirmed) return;
    setWorkingDocId(docId);
    setContentError('');
    try {
      const res = await fetch(`${API}/kb/documents/${docId}`, { method: 'DELETE' });
      if (!res.ok) {
        setContentError(await res.text());
        showToast('error', 'Delete failed');
        return;
      }
      if (contentDoc?.doc_id === docId) {
        setContentDoc(null);
        setContentText('');
      }
      await loadDocs();
      showToast('success', 'Document deleted successfully');
    } catch (err) {
      setContentError(`Failed to delete document: ${String(err)}`);
      showToast('error', 'Delete error');
    } finally {
      setWorkingDocId(null);
    }
  };

  const saveDoc = async () => {
    if (!contentDoc || !contentDoc.editable) return;
    setSaving(true);
    setContentError('');
    try {
      const res = await fetch(`${API}/kb/documents/${contentDoc.doc_id}/content`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: contentText }),
      });
      if (!res.ok) {
        setContentError(await res.text());
        showToast('error', 'Save failed');
        return;
      }
      await loadDocs();
      showToast('success', 'Document updated successfully');
    } catch (err) {
      setContentError(`Failed to save document: ${String(err)}`);
      showToast('error', 'Save error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="grid">
      {toast && (
        <div className="card">
          <p className={toast.type === 'success' ? 'status-success' : 'status-error'}>
            {toast.type === 'success' ? `Success: ${toast.message}` : `Error: ${toast.message}`}
          </p>
        </div>
      )}

      <div className="card">
        <h2>Knowledge Base Management</h2>
        <div className="row">
          <input className="input" placeholder="Document title" value={title} onChange={(e) => setTitle(e.target.value)} />
          <input className="input" placeholder="tags: login,payment" value={tags} onChange={(e) => setTags(e.target.value)} />
          <input className="input" type="file" onChange={(e) => setFile(e.target.files?.[0] || null)} />
          <button className="btn" onClick={upload} disabled={!file || !title.trim() || docsLoading}>Upload</button>
        </div>
        {docsError && <p className="status-error" style={{ marginTop: 8 }}>{docsError}</p>}
      </div>

      <div className="card">
        <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Title</th>
              <th>File</th>
              <th>Status</th>
              <th>Error</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {docsLoading && (
              <tr>
                <td colSpan={5} className="muted">Loading documents...</td>
              </tr>
            )}
            {!docsLoading && docs.length === 0 && (
              <tr>
                <td colSpan={5} className="muted">No KB documents uploaded yet.</td>
              </tr>
            )}
            {docs.map((doc) => (
              <tr key={doc.id}>
                <td>{doc.title}</td>
                <td>{doc.filename}</td>
                <td>{doc.ingestion_status}</td>
                <td>{doc.error_message || '-'}</td>
                <td>
                  <div className="row" style={{ gap: 8 }}>
                    <button className="btn secondary" onClick={() => viewDoc(doc.id)} disabled={!!workingDocId}>View</button>
                    <button className="btn secondary" onClick={() => openDoc(doc.id)} disabled={!!workingDocId}>Open</button>
                    <button className="btn secondary" onClick={() => viewDoc(doc.id)} disabled={!!workingDocId}>Edit</button>
                    <button className="btn secondary" onClick={() => deleteDoc(doc.id)} disabled={!!workingDocId}>Delete</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      </div>

      <div className="card">
        <h3>Document Viewer / Editor</h3>
        {contentLoading && <p>Loading content...</p>}
        {contentError && <p className="status-error">{contentError}</p>}
        {!contentLoading && !contentDoc && <p>Select a document and click View or Edit.</p>}
        {!contentLoading && contentDoc && (
          <div>
            <p><strong>File:</strong> {contentDoc.filename}</p>
            <p><strong>Editable:</strong> {contentDoc.editable ? 'Yes' : 'No (non-text file)'}</p>
            {contentDoc.editable ? (
              <>
                <textarea
                  className="input"
                  style={{ minHeight: 260, width: '100%' }}
                  value={contentText}
                  onChange={(e) => setContentText(e.target.value)}
                />
                <div className="row" style={{ marginTop: 8 }}>
                  <button className="btn" onClick={saveDoc} disabled={saving}>
                    {saving ? 'Saving...' : 'Save Changes'}
                  </button>
                </div>
              </>
            ) : (
              <p>Use Open to view this file type in a new tab/window.</p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

import { apiGet } from '@/src/api/client';

// Fetches live API data; render per-request instead of at build time.
export const dynamic = 'force-dynamic';

type RuntimeConfig = Record<string, string | number | null>;

type AuditEvent = {
  id: string;
  org_id: string;
  user_id: string | null;
  action: string;
  entity_type: string;
  entity_id: string;
  metadata_json: Record<string, unknown> | null;
  created_at: string;
};

export default async function AdminPage() {
  let config: RuntimeConfig = {};
  let configError = '';
  let auditEvents: AuditEvent[] = [];
  let auditError = '';
  let usersStatus = 'User provider is not configured yet (501).';

  try {
    config = await apiGet<RuntimeConfig>('/admin/runtime-config');
  } catch (err) {
    configError = String(err);
  }

  try {
    auditEvents = await apiGet<AuditEvent[]>('/admin/audit?limit=50');
  } catch (err) {
    auditError = String(err);
  }

  try {
    await apiGet('/admin/users');
    usersStatus = 'User provider is configured.';
  } catch {
    usersStatus = 'User provider is not configured yet (501).';
  }

  return (
    <div className="grid">
      <div className="card">
        <h2>Admin Dashboard</h2>
        <p className="muted">Operational visibility for runtime and recent system activity.</p>
      </div>

      <div className="card">
        <h3>User & Role Management</h3>
        <p className="muted">{usersStatus}</p>
      </div>

      <div className="card">
        <h3>Runtime Configuration</h3>
        {configError ? (
          <p className="muted" style={{ color: 'crimson' }}>Failed to load runtime config: {configError}</p>
        ) : (
          <ul>
            {Object.entries(config).map(([key, value]) => (
              <li key={key}>
                {key}: {value === null || value === '' ? 'not-set' : String(value)}
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="card">
        <h3>Recent Audit Logs</h3>
        {auditError ? (
          <p className="muted" style={{ color: 'crimson' }}>Failed to load audit logs: {auditError}</p>
        ) : auditEvents.length === 0 ? (
          <p className="muted">No audit events yet.</p>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Time</th>
                <th>Action</th>
                <th>Entity</th>
                <th>Entity ID</th>
                <th>User</th>
              </tr>
            </thead>
            <tbody>
              {auditEvents.map((event) => (
                <tr key={event.id}>
                  <td>{new Date(event.created_at).toLocaleString()}</td>
                  <td>
                    <span className={`badge ${event.action.includes('failed') ? 'badge-failed' : ''}`}>
                      {event.action}
                    </span>
                  </td>
                  <td>{event.entity_type}</td>
                  <td>{event.entity_id}</td>
                  <td>{event.user_id || '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

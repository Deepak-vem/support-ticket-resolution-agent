import { apiGet } from '@/src/api/client';

// Fetches live API data; render per-request instead of at build time.
export const dynamic = 'force-dynamic';

export default async function SettingsPage() {
  const config = await apiGet<Record<string, string | number | null>>('/admin/runtime-config');

  return (
    <div className="card">
      <h2>Settings</h2>
      <p className="muted">Runtime configuration values loaded from backend environment.</p>
      <ul>
        {Object.entries(config).map(([key, value]) => (
          <li key={key}>{key}: {value === null || value === '' ? 'not-set' : String(value)}</li>
        ))}
      </ul>
    </div>
  );
}

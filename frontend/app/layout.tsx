import './globals.css';
import Link from 'next/link';
import React from 'react';

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="shell">
          <aside className="sidebar">
            <h3>Support Agent</h3>
            <div className="muted">Enterprise AI Desk</div>
            <div style={{ marginTop: 16 }}>
              <Link className="nav-item" href="/tickets">Tickets</Link>
              <Link className="nav-item" href="/knowledge-base">Knowledge Base</Link>
              <Link className="nav-item" href="/admin">Admin</Link>
              <Link className="nav-item" href="/settings">Settings</Link>
            </div>
          </aside>
          <main className="main">{children}</main>
        </div>
      </body>
    </html>
  );
}

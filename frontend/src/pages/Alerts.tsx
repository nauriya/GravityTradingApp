import { useEffect, useState } from 'react';
import { CheckCheck, RefreshCw } from 'lucide-react';
import { api } from '../api';
import { RatingBadge } from '../components/Badges';

interface Props {
  onAlertsChanged: () => void;
}

export function Alerts({ onAlertsChanged }: Props) {
  const [data, setData] = useState<any>(null);
  const [genType, setGenType] = useState('');

  const load = () => {
    api.alerts().then(setData);
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id: number) => {
    await api.markAlertRead(id);
    load();
    onAlertsChanged();
  };

  const markAll = async () => {
    await api.markAllAlertsRead();
    load();
    onAlertsChanged();
  };

  const regen = async (type: string) => {
    setGenType(type);
    try {
      await api.regenerateBriefing(type);
      load();
    } finally {
      setGenType('');
    }
  };

  if (!data) return <div className="card text-muted">Loading alerts & daily briefings...</div>;

  return (
    <div className="stack">
      <div className="grid-asymmetric">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Deduplicated Alerts Feed</h2>
              <p className="card-sub">Only meaningful condition shifts trigger alerts — zero notification overload</p>
            </div>
            <button className="btn btn-sm" onClick={markAll}><CheckCheck size={13} /> Mark All Read</button>
          </div>
          <div className="stack" style={{ gap: 9 }}>
            {data.alerts.map((a: any) => (
              <div key={a.id} style={{
                padding: 12,
                borderRadius: 'var(--radius-sm)',
                background: a.is_read ? 'var(--bg-surface-alt)' : 'var(--accent-soft)',
                border: '1px solid var(--border)',
              }}>
                <div className="between" style={{ marginBottom: 4 }}>
                  <div className="row" style={{ gap: 6 }}>
                    <RatingBadge rating={a.severity} />
                    <span className="badge badge-muted">{a.category}</span>
                    {a.symbol && <span className="mono" style={{ fontSize: 11, fontWeight: 600 }}>{a.symbol}</span>}
                  </div>
                  {!a.is_read && <button className="btn btn-sm" onClick={() => markRead(a.id)}>Dismiss</button>}
                </div>
                <div style={{ fontWeight: 600, fontSize: 13 }}>{a.title}</div>
                <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 2 }}>{a.message}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Automated Daily Briefings</h2>
              <p className="card-sub">Morning, Intraday & Evening snapshots</p>
            </div>
          </div>
          <div className="row" style={{ marginBottom: 12 }}>
            {['MORNING', 'INTRADAY', 'EVENING'].map((t) => (
              <button key={t} className="btn btn-sm" disabled={genType === t} onClick={() => regen(t)}>
                <RefreshCw size={12} /> {genType === t ? 'Generating...' : `Generate ${t}`}
              </button>
            ))}
          </div>
          <div className="stack" style={{ gap: 10 }}>
            {data.briefings.map((b: any) => (
              <div key={b.id} style={{ padding: 11, borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-alt)', border: '1px solid var(--border)' }}>
                <div className="between" style={{ marginBottom: 4 }}>
                  <span className="badge badge-accent">{b.briefing_type}</span>
                  <span style={{ fontSize: 10.5, color: 'var(--text-muted)' }}>{b.briefing_date}</span>
                </div>
                <div style={{ fontWeight: 600, fontSize: 12.5 }}>{b.headline}</div>
                <div style={{ fontSize: 11.5, color: 'var(--text-secondary)', marginTop: 4 }}>{b.sections.global_macro_summary}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

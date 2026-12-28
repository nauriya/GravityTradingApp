import React, { useEffect, useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import { api } from '../api';
import { ProvenancePill } from '../components/Badges';

export function Settings() {
  const [data, setData] = useState<any>(null);
  const [prefs, setPrefs] = useState<any>({});
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api.settings().then((d) => {
      setData(d);
      setPrefs(d.preferences);
    });
  }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.updateSettings(prefs);
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  if (!data) return <div className="card text-muted">Loading settings & operational boundary audit...</div>;

  const sb = data.security_boundary;

  return (
    <div className="stack">
      <div className="card" style={{ borderColor: 'rgba(16, 185, 129, 0.35)' }}>
        <div className="card-header">
          <div className="row" style={{ gap: 8 }}>
            <ShieldCheck size={18} className="text-pos" />
            <h2 className="card-title">Security, Compliance & Operational Boundary Audit</h2>
          </div>
          <span className="badge badge-pos">ADVISORY ONLY VERIFIED</span>
        </div>
        <div className="grid-3" style={{ gap: 10, fontSize: 12.5 }}>
          <div style={{ padding: 10, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>Broker Integration: <strong className="text-pos">Disabled ({String(sb.broker_integration_enabled)})</strong></div>
          <div style={{ padding: 10, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>Trade Execution: <strong className="text-pos">Disabled ({String(sb.trade_execution_enabled)})</strong></div>
          <div style={{ padding: 10, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>Broker Credentials Stored: <strong className="text-pos">None ({String(sb.broker_credentials_stored)})</strong></div>
          <div style={{ padding: 10, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>Auto-Purchase Assumptions: <strong className="text-pos">Forbidden ({String(sb.automatic_purchase_assumptions)})</strong></div>
          <div style={{ padding: 10, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>Database Engine: <strong>{sb.database_engine}</strong></div>
          <div style={{ padding: 10, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>AI Chat LLM Key: <strong>{sb.llm_configured ? 'Configured' : 'Grounded Offline Synthesis'}</strong></div>
        </div>
        <p style={{ margin: '10px 0 0', fontSize: 11.5, color: 'var(--text-muted)' }}>{sb.compliance_note}</p>
      </div>

      <form className="card" onSubmit={save}>
        <div className="card-header">
          <div>
            <h2 className="card-title">Capital & Risk Sizing Preferences</h2>
            <p className="card-sub">Used strictly for advisory position-size calculations and concentration warnings</p>
          </div>
          <button type="submit" className="btn btn-primary btn-sm">{saved ? 'Saved!' : 'Save Preferences'}</button>
        </div>
        <div className="grid-3">
          <div className="field">
            <label>Assumed Research Capital (₹)</label>
            <input className="input mono" type="number" value={prefs.capital_inr || ''} onChange={(e) => setPrefs({ ...prefs, capital_inr: Number(e.target.value) })} />
          </div>
          <div className="field">
            <label>Max Risk Per Trade (%)</label>
            <input className="input mono" type="number" step="0.1" value={prefs.max_risk_per_trade_pct || ''} onChange={(e) => setPrefs({ ...prefs, max_risk_per_trade_pct: Number(e.target.value) })} />
          </div>
          <div className="field">
            <label>Sector Concentration Limit (%)</label>
            <input className="input mono" type="number" step="1" value={prefs.max_sector_exposure_pct || ''} onChange={(e) => setPrefs({ ...prefs, max_sector_exposure_pct: Number(e.target.value) })} />
          </div>
          <div className="field">
            <label>Default Horizon</label>
            <select className="select" value={prefs.default_horizon || '90D'} onChange={(e) => setPrefs({ ...prefs, default_horizon: e.target.value })}>
              {['5D', '15D', '30D', '45D', '60D', '90D', '180D', '1Y', 'LONG_TERM'].map((h) => <option key={h} value={h}>{h}</option>)}
            </select>
          </div>
          <div className="field">
            <label>Risk Profile</label>
            <select className="select" value={prefs.risk_profile || 'MODERATE'} onChange={(e) => setPrefs({ ...prefs, risk_profile: e.target.value })}>
              <option value="CONSERVATIVE">Conservative</option>
              <option value="MODERATE">Moderate</option>
              <option value="AGGRESSIVE">Aggressive</option>
            </select>
          </div>
          <div className="field">
            <label>Alert Min Severity</label>
            <select className="select" value={prefs.alert_min_severity || 'MEDIUM'} onChange={(e) => setPrefs({ ...prefs, alert_min_severity: e.target.value })}>
              <option value="LOW">Low</option>
              <option value="MEDIUM">Medium</option>
              <option value="HIGH">High</option>
            </select>
          </div>
        </div>
      </form>

      <div className="card">
        <h2 className="card-title" style={{ marginBottom: 10 }}>Data Sources & Provider Abstraction Layer</h2>
        <div className="table-wrap">
          <table className="data-table">
            <thead><tr><th>Provider</th><th>Domain</th><th>Type</th><th>Freshness</th><th>Quality</th><th>Notes</th></tr></thead>
            <tbody>
              {data.data_sources.map((ds: any) => (
                <tr key={ds.code}>
                  <td style={{ fontWeight: 600 }}>{ds.name}</td>
                  <td><span className="badge badge-muted">{ds.domain}</span></td>
                  <td className="mono" style={{ fontSize: 11.5 }}>{ds.provider_type}</td>
                  <td><ProvenancePill status={ds.data_freshness} /></td>
                  <td className="mono">{ds.quality_score > 0 ? `${ds.quality_score}/100` : '—'}</td>
                  <td style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>{ds.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

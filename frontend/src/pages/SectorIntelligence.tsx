import { useEffect, useState } from 'react';
import { SlidersHorizontal } from 'lucide-react';
import { api } from '../api';
import type { NavPage, SectorItem } from '../types';
import { formatPct, RatingBadge, ScoreBar } from '../components/Badges';

interface Props {
  initialSlug?: string;
  onNavigate: (page: NavPage, symbol?: string) => void;
}

const PILLAR_LABELS: { key: string; label: string }[] = [
  { key: 'macro_outlook', label: 'Macro Outlook' },
  { key: 'gov_policy', label: 'Govt Policy & Reg' },
  { key: 'global_geo', label: 'Global & Geopolitics' },
  { key: 'industry_growth', label: 'Industry Growth' },
  { key: 'tech_innovation', label: 'Tech & Innovation' },
  { key: 'sustainability', label: 'Sustainability / ESG' },
  { key: 'financial_strength', label: 'Financial Strength' },
  { key: 'momentum_valuation', label: 'Momentum & Valuation' },
];

export function SectorIntelligence({ initialSlug, onNavigate }: Props) {
  const [horizon, setHorizon] = useState('DEFAULT');
  const [group, setGroup] = useState('ALL');
  const [emergingOnly, setEmergingOnly] = useState(false);
  const [data, setData] = useState<any>(null);
  const [selected, setSelected] = useState<any>(null);
  const [showWeights, setShowWeights] = useState(false);
  const [weights, setWeights] = useState<Record<string, number>>({});
  const [savingWeights, setSavingWeights] = useState(false);

  const load = () => {
    api.sectors(horizon, group, emergingOnly).then((res) => {
      setData(res);
      setWeights(res.weights);
    });
  };

  useEffect(() => {
    load();
  }, [horizon, group, emergingOnly]);

  useEffect(() => {
    if (initialSlug) {
      api.sectorDetail(initialSlug).then(setSelected).catch(() => {});
    }
  }, [initialSlug]);

  const handleSaveWeights = async () => {
    setSavingWeights(true);
    try {
      await api.updateSectorWeights({ horizon, ...weights });
      load();
    } finally {
      setSavingWeights(false);
    }
  };

  if (!data) return <div className="card text-muted">Loading 41-sector intelligence matrix...</div>;

  const weightSum = Object.values(weights).reduce((a, b) => a + Number(b || 0), 0);

  return (
    <div className="stack">
      <div className="between">
        <div className="row">
          <div className="tabs">
            {['DEFAULT', 'SHORT_TERM', 'MEDIUM_TERM', 'LONG_TERM'].map((h) => (
              <button key={h} className={`tab ${horizon === h ? 'active' : ''}`} onClick={() => setHorizon(h)}>
                {h.replace('_', ' ')}
              </button>
            ))}
          </div>
          <select className="select" value={group} onChange={(e) => setGroup(e.target.value)}>
            <option value="ALL">All Groups</option>
            {data.groups.map((g: string) => <option key={g} value={g}>{g}</option>)}
          </select>
          <label className="row" style={{ gap: 6, fontSize: 12, cursor: 'pointer' }}>
            <input type="checkbox" checked={emergingOnly} onChange={(e) => setEmergingOnly(e.target.checked)} />
            Emerging Themes Only
          </label>
        </div>
        <button className="btn btn-sm" onClick={() => setShowWeights(!showWeights)}>
          <SlidersHorizontal size={13} /> Configure Weights ({weightSum.toFixed(0)}%)
        </button>
      </div>

      {showWeights && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">8-Factor Weighted Scoring Model ({horizon})</h2>
              <p className="card-sub">Adjust pillar weights — scores normalize automatically. Save persists to database.</p>
            </div>
            <button className="btn btn-primary btn-sm" onClick={handleSaveWeights} disabled={savingWeights}>
              {savingWeights ? 'Saving...' : 'Save & Re-Score Sectors'}
            </button>
          </div>
          <div className="grid-4">
            {PILLAR_LABELS.map((p) => (
              <div key={p.key} className="field">
                <div className="between">
                  <label>{p.label}</label>
                  <span className="mono" style={{ fontSize: 11.5 }}>{Number(weights[p.key] || 0).toFixed(0)}%</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={40}
                  value={weights[p.key] || 0}
                  onChange={(e) => setWeights({ ...weights, [p.key]: Number(e.target.value) })}
                />
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Rotation Insights */}
      <div className="grid-4">
        {data.rotation_insights.map((ins: any, i: number) => (
          <div key={i} className="kpi-card">
            <div className="between" style={{ marginBottom: 4 }}>
              <span className="kpi-label">{ins.direction.replace(/_/g, ' ')}</span>
            </div>
            <div style={{ fontWeight: 600, fontSize: 13 }}>{ins.theme}</div>
            <div className="kpi-foot">{ins.summary}</div>
          </div>
        ))}
      </div>

      {/* Main Ranking Table */}
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Sector Attractiveness Ranking ({data.sectors.length} Sectors)</h2>
            <p className="card-sub">Click any sector row to inspect 6-month history, 8-factor breakdown, and constituent stocks</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Sector</th>
                <th>Score</th>
                <th>Rating</th>
                <th>Phase</th>
                <th>1M Perf</th>
                <th>RS vs Nifty</th>
                <th>FII / DII</th>
                <th>Valuation</th>
                <th>ESG Risk</th>
              </tr>
            </thead>
            <tbody>
              {data.sectors.map((s: SectorItem, idx: number) => (
                <tr key={s.slug} className="clickable" onClick={() => api.sectorDetail(s.slug).then(setSelected)}>
                  <td className="mono text-muted">{idx + 1}</td>
                  <td>
                    <div style={{ fontWeight: 600 }}>{s.name} {s.is_emerging && <span className="badge badge-info" style={{ fontSize: 9.5, marginLeft: 4 }}>EMERGING</span>}</div>
                    <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{s.parent_group} · {s.benchmark_index}</div>
                  </td>
                  <td style={{ width: 120 }}><ScoreBar score={s.composite_score} /></td>
                  <td><RatingBadge rating={s.sector_rating} /></td>
                  <td><RatingBadge rating={s.rotation_phase} /></td>
                  <td className={`mono ${s.perf_1m_pct >= 0 ? 'text-pos' : 'text-neg'}`}>{formatPct(s.perf_1m_pct)}</td>
                  <td className="mono">{s.relative_strength_vs_nifty.toFixed(2)}x</td>
                  <td style={{ fontSize: 11 }}>{s.fii_flow_bias} / {s.dii_flow_bias}</td>
                  <td><RatingBadge rating={s.valuation_assessment} /></td>
                  <td><span className={`badge ${s.esg_risk_level === 'HIGH' ? 'badge-neg' : s.esg_risk_level === 'MODERATE' ? 'badge-warn' : 'badge-pos'}`}>{s.esg_risk_level}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Detail Drawer */}
      {selected && (
        <div className="drawer-backdrop" onClick={() => setSelected(null)}>
          <div className="drawer-panel" onClick={(e) => e.stopPropagation()}>
            <div className="between" style={{ marginBottom: 14 }}>
              <div>
                <h2 style={{ margin: 0 }}>{selected.sector.name}</h2>
                <div className="row" style={{ marginTop: 6 }}>
                  <RatingBadge rating={selected.sector.sector_rating} />
                  <RatingBadge rating={selected.sector.rotation_phase} />
                  <RatingBadge rating={selected.sector.valuation_assessment} />
                </div>
              </div>
              <button className="btn btn-sm" onClick={() => setSelected(null)}>Close</button>
            </div>
            <p style={{ fontSize: 12.5, color: 'var(--text-secondary)' }}>{selected.sector.reasoning}</p>

            <h3 style={{ fontSize: 13, marginTop: 18 }}>8-Factor Pillar Scores</h3>
            <div className="grid-2" style={{ gap: 10 }}>
              {PILLAR_LABELS.map((p) => (
                <div key={p.key} style={{ padding: 9, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>
                  <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 4 }}>{p.label}</div>
                  <ScoreBar score={selected.sector.pillar_scores[p.key] || 0} />
                </div>
              ))}
            </div>

            <div className="stack" style={{ marginTop: 16, fontSize: 12.5, gap: 10 }}>
              <div style={{ padding: 10, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>
                <strong>Geopolitical Impact:</strong> {selected.sector.geopolitical_impact}
              </div>
              <div style={{ padding: 10, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>
                <strong>Policy & Regulatory Impact:</strong> {selected.sector.policy_impact}
              </div>
              <div style={{ padding: 10, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>
                <strong>Sustainability / ESG:</strong> {selected.sector.sustainability_outlook}
              </div>
            </div>

            <h3 style={{ fontSize: 13, marginTop: 18 }}>Ranked Constituent Equities ({selected.ranked_stocks.length})</h3>
            {selected.ranked_stocks.length === 0 ? (
              <div className="text-muted" style={{ fontSize: 12 }}>Flagship equities for this sub-sector queued for next ingestion wave.</div>
            ) : (
              <div className="stack" style={{ gap: 8 }}>
                {selected.ranked_stocks.map((st: any) => (
                  <div key={st.symbol} className="between" style={{ padding: '9px 11px', background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)', cursor: 'pointer' }} onClick={() => { setSelected(null); onNavigate('research', st.symbol); }}>
                    <div>
                      <div style={{ fontWeight: 600 }}>{st.symbol} <span className="text-muted" style={{ fontWeight: 400, fontSize: 11.5 }}>{st.name}</span></div>
                      <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Fund {st.fundamental_score.toFixed(1)} · Tech {st.technical_score.toFixed(1)} · Sent {st.sentiment_score.toFixed(1)}</div>
                    </div>
                    <span className="mono" style={{ fontWeight: 700 }}>{st.overall_quality_score.toFixed(1)}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

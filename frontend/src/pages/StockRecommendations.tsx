import { useEffect, useState } from 'react';
import { History, PlusCircle, ShieldAlert } from 'lucide-react';
import { api } from '../api';
import type { NavPage, RecommendationItem } from '../types';
import { formatINR, formatPct, HorizonBadge, RatingBadge, ScoreBar } from '../components/Badges';

interface Props {
  onNavigate: (page: NavPage, symbol?: string) => void;
}

const HORIZONS = ['ALL', '5D', '15D', '30D', '45D', '60D', '90D', '180D', '1Y', 'LONG_TERM'];

export function StockRecommendations({ onNavigate }: Props) {
  const [horizon, setHorizon] = useState('ALL');
  const [clsFilter, setClsFilter] = useState('ALL');
  const [includePaper, setIncludePaper] = useState(false);
  const [recs, setRecs] = useState<RecommendationItem[]>([]);
  const [stocks, setStocks] = useState<any[]>([]);
  const [selected, setSelected] = useState<RecommendationItem | null>(null);
  const [events, setEvents] = useState<any[]>([]);
  const [genSymbol, setGenSymbol] = useState('ICICIBANK');
  const [genHorizon, setGenHorizon] = useState('30D');
  const [genPaper, setGenPaper] = useState(false);
  const [generating, setGenerating] = useState(false);

  const load = () => {
    api.recommendations({ horizon, classification: clsFilter, include_paper: includePaper }).then((d) => setRecs(d.recommendations));
  };

  useEffect(() => {
    api.stocks().then(setStocks);
  }, []);

  useEffect(() => {
    load();
  }, [horizon, clsFilter, includePaper]);

  const openDetail = async (r: RecommendationItem) => {
    setSelected(r);
    const ev = await api.recEvents(r.id);
    setEvents(ev);
  };

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      const created = await api.generateRecommendation({ symbol: genSymbol, horizon: genHorizon, is_paper: genPaper });
      if (genPaper && !includePaper) setIncludePaper(true);
      load();
      openDetail(created);
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="stack">
      {/* On-demand recommendation generator */}
      <div className="card">
        <div className="between">
          <div>
            <h2 className="card-title">Generate Fresh AI Recommendation (All 9 Horizons)</h2>
            <p className="card-sub">Every generated call is appended permanently to the immutable recommendation audit ledger</p>
          </div>
          <div className="row">
            <select className="select" value={genSymbol} onChange={(e) => setGenSymbol(e.target.value)}>
              {stocks.map((s) => <option key={s.symbol} value={s.symbol}>{s.symbol} — {s.name}</option>)}
            </select>
            <select className="select" value={genHorizon} onChange={(e) => setGenHorizon(e.target.value)}>
              {HORIZONS.filter((h) => h !== 'ALL').map((h) => <option key={h} value={h}>{h}</option>)}
            </select>
            <label className="row" style={{ gap: 5, fontSize: 12, cursor: 'pointer' }}>
              <input type="checkbox" checked={genPaper} onChange={(e) => setGenPaper(e.target.checked)} />
              Paper
            </label>
            <button id="btn-gen-rec" className="btn btn-primary btn-sm" onClick={handleGenerate} disabled={generating}>
              <PlusCircle size={13} /> {generating ? 'Generating...' : 'Generate'}
            </button>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="between">
        <div className="tabs">
          {HORIZONS.map((h) => (
            <button key={h} className={`tab ${horizon === h ? 'active' : ''}`} onClick={() => setHorizon(h)}>
              {h.replace('_', ' ')}
            </button>
          ))}
        </div>
        <div className="row">
          <select className="select" value={clsFilter} onChange={(e) => setClsFilter(e.target.value)}>
            {['ALL', 'STRONG BUY', 'BUY', 'HOLD', 'WATCHLIST', 'PARTIAL PROFIT BOOKING', 'SELL', 'AVOID'].map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
          <label className="row" style={{ gap: 5, fontSize: 12, cursor: 'pointer' }}>
            <input type="checkbox" checked={includePaper} onChange={(e) => setIncludePaper(e.target.checked)} />
            Show Paper Recs
          </label>
        </div>
      </div>

      {/* Main Recommendations Table */}
      <div className="card">
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Symbol / Sector</th>
                <th>Horizon</th>
                <th>Action</th>
                <th>CMP</th>
                <th>Entry Range</th>
                <th>T1 / T2</th>
                <th>SL</th>
                <th>R:R</th>
                <th>Confidence</th>
                <th>Sizing / Risk</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {recs.map((r) => (
                <tr key={r.id} className="clickable" onClick={() => openDetail(r)}>
                  <td>
                    <div className="row" style={{ gap: 6 }}>
                      <span style={{ fontWeight: 600 }}>{r.symbol}</span>
                      {r.is_paper && <span className="badge badge-info" style={{ fontSize: 9.5 }}>PAPER</span>}
                      {r.concentration_overlay?.level === 'HIGH' && (
                        <span title={r.concentration_overlay.message}><ShieldAlert size={13} className="text-warn" /></span>
                      )}
                    </div>
                    <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{r.sector_name}</div>
                  </td>
                  <td><HorizonBadge horizon={r.horizon} /></td>
                  <td><RatingBadge rating={r.classification} /></td>
                  <td className="mono">{formatINR(r.current_price, 1)}</td>
                  <td className="mono" style={{ fontSize: 11.5 }}>{formatINR(r.entry_low, 0)}–{formatINR(r.entry_high, 0)}</td>
                  <td className="mono text-pos" style={{ fontSize: 11.5 }}>{formatINR(r.target_1, 0)} / {formatINR(r.target_2, 0)}</td>
                  <td className="mono text-neg">{formatINR(r.stop_loss, 1)}</td>
                  <td className="mono" style={{ fontWeight: 600 }}>{r.risk_reward_ratio.toFixed(2)}x</td>
                  <td style={{ width: 108 }}><ScoreBar score={r.confidence_score} /></td>
                  <td className="mono" style={{ fontSize: 11.5 }}>
                    {r.position_sizing?.valid ? `${r.position_sizing.recommended_qty} sh` : '—'}
                    <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>{r.risk_classification}</div>
                  </td>
                  <td>
                    <RatingBadge rating={r.status} />
                    {r.status !== 'ACTIVE' && <div className={`mono ${r.return_pct >= 0 ? 'text-pos' : 'text-neg'}`} style={{ fontSize: 10.5 }}>{formatPct(r.return_pct)}</div>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* 24-Field Detail + Immutable Audit Drawer */}
      {selected && (
        <div className="drawer-backdrop" onClick={() => setSelected(null)}>
          <div className="drawer-panel" onClick={(e) => e.stopPropagation()}>
            <div className="between" style={{ marginBottom: 12 }}>
              <div>
                <h2 style={{ margin: 0 }}>{selected.company_name} ({selected.symbol})</h2>
                <div className="row" style={{ marginTop: 6 }}>
                  <RatingBadge rating={selected.classification} />
                  <HorizonBadge horizon={selected.horizon} />
                  <RatingBadge rating={selected.status} />
                  {selected.is_paper && <span className="badge badge-info">PAPER</span>}
                </div>
              </div>
              <div className="row">
                <button className="btn btn-sm" onClick={() => { setSelected(null); onNavigate('research', selected.symbol); }}>Deep Research</button>
                <button className="btn btn-sm" onClick={() => setSelected(null)}>Close</button>
              </div>
            </div>

            {selected.concentration_overlay && (
              <div style={{
                padding: '9px 11px',
                borderRadius: 'var(--radius-sm)',
                background: selected.concentration_overlay.level === 'HIGH' ? 'var(--warn-soft)' : 'var(--bg-surface-alt)',
                fontSize: 12,
                marginBottom: 12,
              }}>
                <strong>Portfolio Concentration Overlay:</strong> {selected.concentration_overlay.message}
              </div>
            )}

            <div className="grid-3" style={{ gap: 8, marginBottom: 14 }}>
              <div className="kpi-card" style={{ padding: 10 }}>
                <div className="kpi-label">Entry Zone</div>
                <div className="mono" style={{ fontSize: 13.5, fontWeight: 700 }}>{formatINR(selected.entry_low, 1)}–{formatINR(selected.entry_high, 1)}</div>
              </div>
              <div className="kpi-card" style={{ padding: 10 }}>
                <div className="kpi-label">Targets (T1 / T2)</div>
                <div className="mono text-pos" style={{ fontSize: 13.5, fontWeight: 700 }}>{formatINR(selected.target_1, 1)} / {formatINR(selected.target_2, 1)}</div>
              </div>
              <div className="kpi-card" style={{ padding: 10 }}>
                <div className="kpi-label">SL / Trail SL</div>
                <div className="mono text-neg" style={{ fontSize: 13.5, fontWeight: 700 }}>{formatINR(selected.stop_loss, 1)} / {formatINR(selected.trailing_stop_loss, 1)}</div>
              </div>
              <div className="kpi-card" style={{ padding: 10 }}>
                <div className="kpi-label">Upside / Downside</div>
                <div className="mono" style={{ fontSize: 13, fontWeight: 600 }}><span className="text-pos">+{selected.potential_upside_pct}%</span> / <span className="text-neg">-{selected.potential_downside_pct}%</span></div>
              </div>
              <div className="kpi-card" style={{ padding: 10 }}>
                <div className="kpi-label">Risk / Reward</div>
                <div className="mono" style={{ fontSize: 14, fontWeight: 700 }}>{selected.risk_reward_ratio.toFixed(2)}x</div>
              </div>
              <div className="kpi-card" style={{ padding: 10 }}>
                <div className="kpi-label">Calibrated Conf.</div>
                <div className="mono" style={{ fontSize: 14, fontWeight: 700 }}>{selected.confidence_score.toFixed(1)}/100</div>
              </div>
            </div>

            <div className="grid-3" style={{ gap: 8, marginBottom: 14, fontSize: 12 }}>
              <div style={{ padding: 8, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>Sector: <strong>{selected.sector_score}</strong></div>
              <div style={{ padding: 8, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>Fundamental: <strong>{selected.fundamental_score}</strong></div>
              <div style={{ padding: 8, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>Technical: <strong>{selected.technical_score}</strong></div>
            </div>

            {selected.position_sizing?.valid && (
              <div style={{ padding: 10, background: 'var(--accent-soft)', borderRadius: 'var(--radius-sm)', fontSize: 12, marginBottom: 12 }}>
                <strong>Advisory Position Sizing:</strong> {selected.position_sizing.recommended_qty} shares (~{formatINR(selected.position_sizing.position_value_inr)}, {selected.position_sizing.allocation_pct}% of capital, risk at SL {formatINR(selected.position_sizing.risk_amount_inr)}). Binding limit: {selected.position_sizing.binding_constraint}.
              </div>
            )}

            <div className="stack" style={{ fontSize: 12.5, gap: 10 }}>
              <div><strong>Rationale:</strong> {selected.rationale}</div>
              <div><strong>Sentiment:</strong> {selected.sentiment_assessment}</div>
              <div><strong>Expected Duration:</strong> {selected.expected_holding_duration} · <strong>Next Review:</strong> {selected.next_review_date}</div>
              <div><strong>Evidence:</strong><ul style={{ margin: '4px 0 0', paddingLeft: 18 }}>{selected.evidence.map((e, i) => <li key={i}>{e}</li>)}</ul></div>
              <div><strong>Key Risks:</strong><ul style={{ margin: '4px 0 0', paddingLeft: 18 }}>{selected.key_risks.map((e, i) => <li key={i}>{e}</li>)}</ul></div>
              <div><strong>Invalidation Conditions:</strong><ul style={{ margin: '4px 0 0', paddingLeft: 18 }}>{selected.invalidation_conditions.map((e, i) => <li key={i}>{e}</li>)}</ul></div>
              <div><strong>Events to Monitor:</strong><ul style={{ margin: '4px 0 0', paddingLeft: 18 }}>{selected.events_to_monitor.map((e, i) => <li key={i}>{e}</li>)}</ul></div>
            </div>

            <h3 style={{ fontSize: 13, marginTop: 20, display: 'flex', alignItems: 'center', gap: 6 }}>
              <History size={14} /> Immutable Audit History (Append-Only)
            </h3>
            <div className="stack" style={{ gap: 7 }}>
              {events.map((ev) => (
                <div key={ev.id} style={{ padding: 9, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)', fontSize: 12 }}>
                  <div className="between">
                    <span className="mono" style={{ fontWeight: 600 }}>{ev.event_type} · {ev.new_classification} ({ev.new_status})</span>
                    <span style={{ fontSize: 10.5, color: 'var(--text-muted)' }}>{new Date(ev.created_at).toLocaleString('en-IN')}</span>
                  </div>
                  <div style={{ color: 'var(--text-secondary)', marginTop: 3 }}>Price: {formatINR(ev.market_price, 1)} — {ev.reasoning}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

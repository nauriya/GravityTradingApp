import { useEffect, useState } from 'react';
import { ArrowRight, AlertTriangle, CheckCircle2, Info, TrendingDown, TrendingUp } from 'lucide-react';
import { api } from '../api';
import type { NavPage } from '../types';
import { formatINR, formatPct, HorizonBadge, RatingBadge, ScoreBar } from '../components/Badges';

interface Props {
  onNavigate: (page: NavPage, symbol?: string, sectorSlug?: string) => void;
  refreshTick: number;
}

function heatBg(score: number): string {
  if (score >= 80) return 'rgba(16, 185, 129, 0.24)';
  if (score >= 73) return 'rgba(14, 165, 164, 0.20)';
  if (score >= 66) return 'rgba(56, 189, 248, 0.14)';
  if (score >= 60) return 'rgba(245, 158, 11, 0.16)';
  return 'rgba(239, 68, 68, 0.20)';
}

export function ExecutiveDashboard({ onNavigate, refreshTick }: Props) {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api.dashboard().then(setData).catch((e) => setError(e.message));
  }, [refreshTick]);

  if (error) return <div className="card text-neg">Failed to load dashboard: {error}</div>;
  if (!data) return <div className="card text-muted">Loading executive intelligence briefing...</div>;

  const mp = data.market_pulse;
  const ms = data.my_stocks_summary;

  return (
    <div className="stack">
      <div className="notice-bar">
        <div className="row">
          <Info size={14} className="text-accent" />
          <span>{data.provenance.notice}</span>
        </div>
        <span className="badge badge-pos">Zero Broker Execution</span>
      </div>

      {/* Top KPI Row */}
      <div className="grid-5">
        <div className="kpi-card">
          <div className="kpi-label">Sectors Tracked</div>
          <div className="kpi-value">{mp.total_sectors_tracked}</div>
          <div className="kpi-foot"><span className="text-pos">{mp.attractive_sector_count} Overweight</span> · <span className="text-neg">{mp.caution_sector_count} Caution</span></div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Active AI Recs</div>
          <div className="kpi-value">{mp.active_recommendations}</div>
          <div className="kpi-foot">Across 9 horizons (5D → 5Y+)</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Historical Win Rate</div>
          <div className="kpi-value text-pos">{mp.win_rate_pct.toFixed(1)}%</div>
          <div className="kpi-foot">Avg Return {formatPct(mp.avg_return_pct, 2)} (AI Ledger)</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">My Manual Stocks</div>
          <div className="kpi-value">{ms.active_stock_count}</div>
          <div className="kpi-foot">
            {ms.active_stock_count > 0
              ? `${formatINR(ms.total_current_value_inr)} (${formatPct(ms.total_unrealised_pnl_pct)})`
              : 'Manual entry only — 0 logged'}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Unread Alerts</div>
          <div className="kpi-value">{mp.unread_alerts}</div>
          <div className="kpi-foot">Deduplicated meaningful shifts</div>
        </div>
      </div>

      {/* Key Macro Strip */}
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Global & Domestic Macro Pulse</h2>
            <p className="card-sub">Engine 1 foundation driving sector attractiveness weights</p>
          </div>
          <button className="btn btn-sm" onClick={() => onNavigate('market')}>
            Full Macro & Geopolitics <ArrowRight size={13} />
          </button>
        </div>
        <div className="grid-4">
          {data.key_macros.map((m: any) => (
            <div key={m.code} style={{ padding: '10px 12px', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-alt)', border: '1px solid var(--border)' }}>
              <div className="between" style={{ flexWrap: 'nowrap', gap: 6 }}>
                <span style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={m.name}>{m.name}</span>
                <span className="badge badge-muted" style={{ fontSize: 9.5, flexShrink: 0 }}>{m.region}</span>
              </div>
              <div className="between" style={{ marginTop: 4 }}>
                <span className="mono" style={{ fontSize: 16, fontWeight: 700 }}>
                  {m.unit === '₹ Cr' ? `${m.value.toLocaleString('en-IN')} Cr` : `${m.value}${m.unit === 'idx' ? '' : ` ${m.unit}`}`}
                </span>
                <RatingBadge rating={m.equity_impact} />
              </div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 3 }}>Prev: {m.previous_value.toLocaleString('en-IN')} {m.unit}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Heatmap + Briefings */}
      <div className="grid-asymmetric">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">41-Sector Attractiveness Heatmap</h2>
              <p className="card-sub">Click any sector tile to explore scores, rotation & constituent stocks</p>
            </div>
            <button className="btn btn-sm" onClick={() => onNavigate('sectors')}>
              Open Matrix <ArrowRight size={13} />
            </button>
          </div>
          <div className="heatmap-grid">
            {data.sector_heatmap.slice(0, 20).map((s: any) => (
              <button
                key={s.slug}
                className="heat-tile"
                style={{ background: heatBg(s.score) }}
                onClick={() => onNavigate('sectors', undefined, s.slug)}
              >
                <div style={{ fontSize: 11.5, fontWeight: 600, color: 'var(--text-primary)', lineHeight: 1.25 }}>{s.name}</div>
                <div className="between" style={{ marginTop: 6 }}>
                  <span className="mono" style={{ fontSize: 13.5, fontWeight: 700 }}>{s.score.toFixed(1)}</span>
                  <span className="mono" style={{ fontSize: 11, color: s.perf_1m >= 0 ? 'var(--pos)' : 'var(--neg)' }}>
                    {formatPct(s.perf_1m)}
                  </span>
                </div>
                <div style={{ fontSize: 10, color: 'var(--text-secondary)', marginTop: 2 }}>{s.phase}</div>
              </button>
            ))}
          </div>
        </div>

        <div className="stack">
          {/* Morning Briefing */}
          {data.morning_brief && (
            <div className="card">
              <div className="card-header">
                <div>
                  <h2 className="card-title">Morning Pre-Market Briefing</h2>
                  <p className="card-sub">{data.morning_brief.headline}</p>
                </div>
                <button className="btn btn-sm" onClick={() => onNavigate('alerts')}>All Briefings</button>
              </div>
              <p style={{ fontSize: 12.5, color: 'var(--text-secondary)', margin: '0 0 10px' }}>
                {data.morning_brief.sections.global_macro_summary}
              </p>
              <div className="stack" style={{ gap: 7 }}>
                {(data.morning_brief.sections.geopolitical_highlights || []).map((g: any, i: number) => (
                  <div key={i} className="between" style={{ fontSize: 12, padding: '6px 9px', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-alt)' }}>
                    <span style={{ flex: 1 }}>{g.title}</span>
                    <RatingBadge rating={g.status} />
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Caution Sectors */}
          <div className="card">
            <div className="card-header">
              <div>
                <h2 className="card-title">Sectors to Avoid / Underweight</h2>
                <p className="card-sub">Lowest composite scores after valuation & flow guards</p>
              </div>
              <TrendingDown size={16} className="text-neg" />
            </div>
            <div className="stack" style={{ gap: 8 }}>
              {data.avoid_sectors.map((s: any) => (
                <div key={s.slug} className="between" style={{ fontSize: 12.5 }}>
                  <span>{s.name}</span>
                  <div className="row" style={{ gap: 8 }}>
                    <span className="mono text-neg">{formatPct(s.perf_1m_pct)}</span>
                    <RatingBadge rating={s.sector_rating} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Top Opportunities Table */}
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Top New Stock Opportunities</h2>
            <p className="card-sub">Highest-conviction active AI recommendations combining Sector, Fundamental, Technical & News pillars</p>
          </div>
          <button className="btn btn-sm" onClick={() => onNavigate('stock-recs')}>
            View All Horizons <ArrowRight size={13} />
          </button>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Symbol</th>
                <th>Sector</th>
                <th>Horizon</th>
                <th>Action</th>
                <th>CMP</th>
                <th>Entry Zone</th>
                <th>Target 1</th>
                <th>Stop-Loss</th>
                <th>R:R</th>
                <th>Confidence</th>
              </tr>
            </thead>
            <tbody>
              {data.top_opportunities.map((r: any) => (
                <tr key={r.id} className="clickable" onClick={() => onNavigate('research', r.symbol)}>
                  <td>
                    <div style={{ fontWeight: 600 }}>{r.symbol}</div>
                    <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{r.company_name}</div>
                  </td>
                  <td style={{ fontSize: 12 }}>{r.sector_name}</td>
                  <td><HorizonBadge horizon={r.horizon} /></td>
                  <td><RatingBadge rating={r.classification} /></td>
                  <td className="mono">{formatINR(r.current_price, 1)}</td>
                  <td className="mono" style={{ fontSize: 11.5 }}>{formatINR(r.entry_low, 0)}–{formatINR(r.entry_high, 0)}</td>
                  <td className="mono text-pos">{formatINR(r.target_1, 1)}</td>
                  <td className="mono text-neg">{formatINR(r.stop_loss, 1)}</td>
                  <td className="mono" style={{ fontWeight: 600 }}>{r.risk_reward_ratio.toFixed(2)}x</td>
                  <td style={{ width: 120 }}><ScoreBar score={r.confidence_score} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Upcoming Actions & MY STOCKS Attention */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Upcoming Actions Today</h2>
              <p className="card-sub">Stocks approaching buying zones, targets, or stop-loss</p>
            </div>
            <CheckCircle2 size={16} className="text-accent" />
          </div>
          <div className="stack" style={{ gap: 8 }}>
            {(data.upcoming_actions.approaching_buy_zone || []).slice(0, 4).map((it: any, idx: number) => (
              <div key={idx} className="between" style={{ padding: '8px 10px', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-alt)', cursor: 'pointer' }} onClick={() => onNavigate('research', it.symbol)}>
                <div>
                  <span style={{ fontWeight: 600 }}>{it.symbol}</span>{' '}
                  <span className="text-muted" style={{ fontSize: 11.5 }}>({it.horizon}) · Zone {it.entry_range}</span>
                </div>
                <RatingBadge rating={it.classification} />
              </div>
            ))}
            {(data.upcoming_actions.approaching_stop_loss || []).map((it: any, idx: number) => (
              <div key={`sl-${idx}`} className="between" style={{ padding: '8px 10px', borderRadius: 'var(--radius-sm)', background: 'var(--neg-soft)' }}>
                <div className="row" style={{ gap: 6 }}>
                  <AlertTriangle size={14} className="text-neg" />
                  <span style={{ fontWeight: 600 }}>{it.symbol}</span>
                  <span style={{ fontSize: 11.5 }}>within {it.gap_pct}% of SL {formatINR(it.stop_loss, 1)}</span>
                </div>
                <span className="badge badge-neg">WATCH SL</span>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">MY STOCKS — Needs Attention</h2>
              <p className="card-sub">Strictly based on stocks you manually entered</p>
            </div>
            <button className="btn btn-sm" onClick={() => onNavigate('my-stocks')}>Manage MY STOCKS</button>
          </div>
          {ms.active_stock_count === 0 ? (
            <div className="empty-state" style={{ padding: '20px 12px' }}>
              <TrendingUp size={24} />
              <h3>No Manual Holdings Logged Yet</h3>
              <p style={{ fontSize: 12.5, margin: '0 0 12px' }}>
                This platform never assumes you bought a recommended stock. Add actual purchases manually for independent HOLD / SELL monitoring.
              </p>
              <button className="btn btn-primary btn-sm" onClick={() => onNavigate('my-stocks')}>Add Purchased Stock</button>
            </div>
          ) : (
            <div className="stack" style={{ gap: 8 }}>
              {ms.needs_attention.length === 0 ? (
                <div style={{ fontSize: 12.5, color: 'var(--pos)' }}>All manually entered holdings currently rated HOLD with thesis intact.</div>
              ) : (
                ms.needs_attention.map((h: any) => (
                  <div key={h.symbol} className="between" style={{ padding: '8px 10px', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-alt)' }}>
                    <div>
                      <div style={{ fontWeight: 600 }}>{h.symbol} <span className="mono" style={{ fontSize: 11.5, color: h.unrealised_pnl_pct >= 0 ? 'var(--pos)' : 'var(--neg)' }}>{formatPct(h.unrealised_pnl_pct)}</span></div>
                      <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Avg {formatINR(h.weighted_avg_price, 1)} · CMP {formatINR(h.current_price, 1)}</div>
                    </div>
                    <RatingBadge rating={h.ai_evaluation?.ai_action || 'REVIEW'} />
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

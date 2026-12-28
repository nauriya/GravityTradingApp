import { useEffect, useState } from 'react';
import { api } from '../api';
import type { NavPage, SectorItem } from '../types';
import { formatPct, HorizonBadge, RatingBadge, ScoreBar } from '../components/Badges';

interface Props {
  onNavigate: (page: NavPage, symbol?: string) => void;
}

export function SectorRecommendations({ onNavigate }: Props) {
  const [sectors, setSectors] = useState<SectorItem[]>([]);
  const [filter, setFilter] = useState('ALL');

  useEffect(() => {
    api.sectors('DEFAULT').then((d) => setSectors(d.sectors));
  }, []);

  const filtered = filter === 'ALL' ? sectors : sectors.filter((s) => s.sector_rating === filter);

  return (
    <div className="stack">
      <div className="between">
        <div className="tabs">
          {['ALL', 'STRONG OVERWEIGHT', 'OVERWEIGHT', 'NEUTRAL', 'UNDERWEIGHT', 'AVOID'].map((f) => (
            <button key={f} className={`tab ${filter === f ? 'active' : ''}`} onClick={() => setFilter(f)}>
              {f}
            </button>
          ))}
        </div>
        <span className="text-muted" style={{ fontSize: 12 }}>Showing {filtered.length} independent sector theses</span>
      </div>

      <div className="grid-2">
        {filtered.map((s) => (
          <div className="card" key={s.slug}>
            <div className="between" style={{ marginBottom: 8 }}>
              <div>
                <h3 style={{ margin: 0, fontSize: 15 }}>{s.name}</h3>
                <div style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>Index: {s.benchmark_index} · P/E {s.valuation_pe}x (5Y avg {s.valuation_hist_avg_pe}x)</div>
              </div>
              <div className="row" style={{ gap: 6 }}>
                <HorizonBadge horizon={s.recommended_horizon} />
                <RatingBadge rating={s.sector_rating} />
              </div>
            </div>

            <div className="grid-3" style={{ gap: 8, margin: '10px 0' }}>
              <div style={{ padding: 8, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>
                <div style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Attractiveness</div>
                <ScoreBar score={s.composite_score} />
              </div>
              <div style={{ padding: 8, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>
                <div style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase' }}>1M / 1Y Perf</div>
                <div className="mono" style={{ fontSize: 12, fontWeight: 600 }}>
                  <span className={s.perf_1m_pct >= 0 ? 'text-pos' : 'text-neg'}>{formatPct(s.perf_1m_pct)}</span> / <span className={s.perf_1y_pct >= 0 ? 'text-pos' : 'text-neg'}>{formatPct(s.perf_1y_pct)}</span>
                </div>
              </div>
              <div style={{ padding: 8, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>
                <div style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Valuation</div>
                <RatingBadge rating={s.valuation_assessment} />
              </div>
            </div>

            <div style={{ fontSize: 12, color: 'var(--text-secondary)', display: 'grid', gap: 5 }}>
              <div><strong>Short-Term:</strong> {s.short_term_outlook}</div>
              <div><strong>Medium-Term:</strong> {s.medium_term_outlook}</div>
              <div><strong>Long-Term:</strong> {s.long_term_outlook}</div>
              <div><strong>Drivers:</strong> {s.key_drivers.join(' · ')}</div>
              <div><strong>Risks:</strong> {s.major_risks.join(' · ')}</div>
              <div><strong>Policy:</strong> {s.policy_impact}</div>
              <div><strong>Invalidation:</strong> <span className="text-neg">{s.invalidation_conditions[0]}</span></div>
              <div><strong>Upgrade Trigger:</strong> <span className="text-pos">{s.upgrade_conditions[0]}</span></div>
            </div>

            {s.top_companies.length > 0 && (
              <div className="row" style={{ marginTop: 10, paddingTop: 10, borderTop: '1px solid var(--border)', gap: 6 }}>
                <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>Top Companies:</span>
                {s.top_companies.map((sym) => (
                  <button key={sym} className="btn btn-sm mono" onClick={() => onNavigate('research', sym)}>{sym}</button>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

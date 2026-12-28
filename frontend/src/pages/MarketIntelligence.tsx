import { useEffect, useState } from 'react';
import { api } from '../api';
import { RatingBadge } from '../components/Badges';

export function MarketIntelligence() {
  const [data, setData] = useState<any>(null);
  const [tab, setTab] = useState<'macro' | 'geo' | 'news'>('macro');

  useEffect(() => {
    api.marketIntelligence().then(setData);
  }, []);

  if (!data) return <div className="card text-muted">Loading global & Indian macroeconomic intelligence...</div>;

  return (
    <div className="stack">
      <div className="between">
        <div className="tabs">
          <button className={`tab ${tab === 'macro' ? 'active' : ''}`} onClick={() => setTab('macro')}>
            Global & India Macro ({data.global_macro.length + data.india_macro.length})
          </button>
          <button className={`tab ${tab === 'geo' ? 'active' : ''}`} onClick={() => setTab('geo')}>
            Geopolitical 8-Q Framework ({data.geopolitical_events.length})
          </button>
          <button className={`tab ${tab === 'news' ? 'active' : ''}`} onClick={() => setTab('news')}>
            News & Corporate Disclosures ({data.news_feed.length})
          </button>
        </div>
      </div>

      {tab === 'macro' && (
        <div className="grid-2">
          {[{ title: 'Global Economic Indicators', list: data.global_macro }, { title: 'Indian Economic Indicators', list: data.india_macro }].map((grp) => (
            <div className="card" key={grp.title}>
              <div className="card-header">
                <div>
                  <h2 className="card-title">{grp.title}</h2>
                  <p className="card-sub">Trend, previous reading, and assessed equity market impact</p>
                </div>
              </div>
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Indicator</th>
                      <th>Current</th>
                      <th>Prev</th>
                      <th>Impact</th>
                    </tr>
                  </thead>
                  <tbody>
                    {grp.list.map((m: any) => (
                      <tr key={m.code}>
                        <td>
                          <div style={{ fontWeight: 600 }}>{m.name}</div>
                          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{m.commentary}</div>
                        </td>
                        <td className="mono" style={{ fontWeight: 600 }}>{m.value.toLocaleString('en-IN')} {m.unit === 'idx' ? '' : m.unit}</td>
                        <td className="mono text-muted">{m.previous_value.toLocaleString('en-IN')}</td>
                        <td><RatingBadge rating={m.equity_impact} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === 'geo' && (
        <div className="stack">
          {data.geopolitical_events.map((g: any) => (
            <div className="card" key={g.slug}>
              <div className="between" style={{ marginBottom: 10 }}>
                <div>
                  <div className="row" style={{ gap: 8, marginBottom: 4 }}>
                    <RatingBadge rating={g.epistemic_status} />
                    <RatingBadge rating={g.severity} />
                    <span className="badge badge-muted">Net India Bias: {g.net_india_bias}</span>
                  </div>
                  <h3 style={{ margin: 0, fontSize: 15 }}>{g.title}</h3>
                </div>
                <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>{g.source}</span>
              </div>
              <div className="grid-2" style={{ gap: 12, fontSize: 12.5 }}>
                <div style={{ padding: 10, borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-alt)' }}>
                  <strong>1. What Happened?</strong>
                  <p style={{ margin: '4px 0 8px', color: 'var(--text-secondary)' }}>{g.what_happened}</p>
                  <strong>2. Regions Affected:</strong> <span className="text-muted">{g.affected_regions.join(', ')}</span>
                  <br />
                  <strong>3. Industries Affected:</strong> <span className="text-muted">{g.affected_industries.join(', ')}</span>
                </div>
                <div style={{ padding: 10, borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-alt)' }}>
                  <strong>4. Indian Beneficiary Sectors:</strong>{' '}
                  <span className="text-pos">{g.beneficiary_sectors.length ? g.beneficiary_sectors.join(', ') : 'None material'}</span>
                  <br />
                  <strong>5. At-Risk Indian Sectors:</strong>{' '}
                  <span className="text-neg">{g.at_risk_sectors.length ? g.at_risk_sectors.join(', ') : 'Limited'}</span>
                  <br />
                  <strong>8. Listed Companies Affected:</strong> <span className="mono">{g.affected_companies.join(', ')}</span>
                  <p style={{ margin: '8px 0 0', fontSize: 12, color: 'var(--text-secondary)' }}><em>Assessment: {g.economic_assessment}</em></p>
                </div>
                <div style={{ padding: 10, borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-alt)' }}>
                  <strong>6. Short-Term Impact:</strong> <span className="text-secondary">{g.short_term_impact}</span>
                </div>
                <div style={{ padding: 10, borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-alt)' }}>
                  <strong>7. Long-Term Impact:</strong> <span className="text-secondary">{g.long_term_impact}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === 'news' && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Deduplicated News & Exchange Disclosures</h2>
              <p className="card-sub">Distinguishes confirmed facts from market speculation using SHA-256 content hashes</p>
            </div>
          </div>
          <div className="stack" style={{ gap: 10 }}>
            {data.news_feed.map((n: any) => (
              <div key={n.id} style={{ padding: 12, borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-alt)', border: '1px solid var(--border)' }}>
                <div className="between" style={{ marginBottom: 4 }}>
                  <div className="row" style={{ gap: 6 }}>
                    <RatingBadge rating={n.sentiment} />
                    <span className="badge badge-muted">{n.category}</span>
                    <span className={`badge ${n.is_confirmed ? 'badge-pos' : 'badge-warn'}`}>
                      {n.is_confirmed ? 'Confirmed Fact' : 'Speculative'}
                    </span>
                  </div>
                  <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>{n.source} · {new Date(n.published_at).toLocaleDateString('en-IN')}</span>
                </div>
                <div style={{ fontWeight: 600, fontSize: 13.5 }}>{n.title}</div>
                <p style={{ margin: '4px 0 6px', fontSize: 12.5, color: 'var(--text-secondary)' }}>{n.summary}</p>
                <div className="row" style={{ gap: 6, fontSize: 11 }}>
                  <span className="text-muted">Sectors: {n.affected_sectors.join(', ')}</span>
                  {n.affected_symbols.length > 0 && <span className="mono text-accent">Symbols: {n.affected_symbols.join(', ')}</span>}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

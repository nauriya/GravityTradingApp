import { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { BookmarkPlus } from 'lucide-react';
import { api } from '../api';
import { formatINR, formatPct, RatingBadge, ScoreBar } from '../components/Badges';

interface Props {
  initialSymbol?: string;
}

export function StockResearch({ initialSymbol = 'ICICIBANK' }: Props) {
  const [catalog, setCatalog] = useState<any[]>([]);
  const [symbol, setSymbol] = useState(initialSymbol);
  const [horizonGroup, setHorizonGroup] = useState('MEDIUM');
  const [data, setData] = useState<any>(null);
  const [tab, setTab] = useState<'overview' | 'fundamentals' | 'technicals' | 'peers'>('overview');
  const [watchMsg, setWatchMsg] = useState('');

  useEffect(() => {
    api.stocks().then(setCatalog);
  }, []);

  useEffect(() => {
    if (initialSymbol) setSymbol(initialSymbol);
  }, [initialSymbol]);

  useEffect(() => {
    setWatchMsg('');
    api.stockResearch(symbol, horizonGroup).then(setData);
  }, [symbol, horizonGroup]);

  const addWatch = async () => {
    await api.addWatchlist({
      symbol,
      target_entry_price: data?.stock?.current_price ? Math.round(data.stock.current_price * 0.97) : undefined,
      horizon: horizonGroup === 'SHORT' ? '15D' : horizonGroup === 'LONG' ? '1Y' : '90D',
      notes: 'Added from Stock Research Workbench',
    });
    setWatchMsg('Added to Watchlist');
  };

  if (!data) return <div className="card text-muted">Loading deep equity research for {symbol}...</div>;

  const st = data.stock;
  const latestFund = data.fundamentals_history[data.fundamentals_history.length - 1];
  const ind = data.technicals?.indicators || {};

  return (
    <div className="stack">
      {/* Stock Selector Header */}
      <div className="card">
        <div className="between">
          <div className="row" style={{ gap: 12 }}>
            <select className="select mono" value={symbol} onChange={(e) => setSymbol(e.target.value)} style={{ minWidth: 240 }}>
              {catalog.map((s) => <option key={s.symbol} value={s.symbol}>{s.symbol} — {s.name}</option>)}
            </select>
            <div>
              <div style={{ fontWeight: 700, fontSize: 16 }}>
                {st.name} <span className="mono" style={{ color: 'var(--text-muted)', fontWeight: 500, fontSize: 13 }}>({st.exchange}: {st.symbol})</span>
              </div>
              <div style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
                {st.sector_name} · {st.sub_sector} · Template: <strong>{st.sector_template}</strong> · MCap {formatINR(st.market_cap_cr)} Cr
              </div>
            </div>
          </div>

          <div className="row" style={{ gap: 14 }}>
            <div style={{ textAlign: 'right' }}>
              <div className="mono" style={{ fontSize: 20, fontWeight: 700 }}>{formatINR(st.current_price, 2)}</div>
              <div className={`mono ${st.day_change_pct >= 0 ? 'text-pos' : 'text-neg'}`} style={{ fontSize: 12 }}>{formatPct(st.day_change_pct, 2)} today · Deliv {st.delivery_pct}%</div>
            </div>
            <button className="btn btn-sm" onClick={addWatch}><BookmarkPlus size={13} /> {watchMsg || 'Watchlist'}</button>
          </div>
        </div>

        <div className="grid-4" style={{ marginTop: 14 }}>
          <div style={{ padding: 9, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>
            <div className="kpi-label">Sector Score</div>
            <ScoreBar score={st.sector_score} />
          </div>
          <div style={{ padding: 9, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>
            <div className="kpi-label">Fundamental Score</div>
            <ScoreBar score={st.fundamental_score} />
          </div>
          <div style={{ padding: 9, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>
            <div className="kpi-label">Technical ({horizonGroup})</div>
            <ScoreBar score={data.technicals?.technical_score || st.technical_score} />
          </div>
          <div style={{ padding: 9, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>
            <div className="kpi-label">Overall Quality</div>
            <ScoreBar score={st.overall_quality_score} />
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="between">
        <div className="tabs">
          <button className={`tab ${tab === 'overview' ? 'active' : ''}`} onClick={() => setTab('overview')}>Price Action & Thesis</button>
          <button className={`tab ${tab === 'fundamentals' ? 'active' : ''}`} onClick={() => setTab('fundamentals')}>8-Qtr Fundamentals</button>
          <button className={`tab ${tab === 'technicals' ? 'active' : ''}`} onClick={() => setTab('technicals')}>Technical Indicators</button>
          <button className={`tab ${tab === 'peers' ? 'active' : ''}`} onClick={() => setTab('peers')}>Peers & News</button>
        </div>
        <div className="tabs">
          {['SHORT', 'MEDIUM', 'LONG'].map((hg) => (
            <button key={hg} className={`tab ${horizonGroup === hg ? 'active' : ''}`} onClick={() => setHorizonGroup(hg)}>
              {hg}
            </button>
          ))}
        </div>
      </div>

      {tab === 'overview' && (
        <div className="grid-asymmetric">
          <div className="card">
            <div className="card-header">
              <div>
                <h2 className="card-title">140-Session Price Trend (INR)</h2>
                <p className="card-sub">52W Low {formatINR(st.week_52_low, 1)} — 52W High {formatINR(st.week_52_high, 1)} · Setup: {data.technicals?.setup_type}</p>
              </div>
              <RatingBadge rating={data.technicals?.trend_direction || 'NEUTRAL'} />
            </div>
            <div style={{ width: '100%', height: 280 }}>
              <ResponsiveContainer>
                <AreaChart data={data.price_bars}>
                  <defs>
                    <linearGradient id="priceFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#0ea5a4" stopOpacity={0.32} />
                      <stop offset="95%" stopColor="#0ea5a4" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="date" tick={{ fill: 'var(--text-muted)', fontSize: 10 }} minTickGap={30} />
                  <YAxis domain={['auto', 'auto']} tick={{ fill: 'var(--text-muted)', fontSize: 10 }} width={56} />
                  <Tooltip contentStyle={{ background: 'var(--bg-surface)', border: '1px solid var(--border)', borderRadius: 6, fontSize: 12 }} />
                  <Area type="monotone" dataKey="close" stroke="#0ea5a4" strokeWidth={2} fill="url(#priceFill)" name="Close (₹)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card stack" style={{ gap: 12 }}>
            <div>
              <h2 className="card-title">Business & Competitive Moat</h2>
              <p style={{ fontSize: 12.5, color: 'var(--text-secondary)', margin: '6px 0 0' }}>{st.competitive_moat}</p>
            </div>
            <div className="row" style={{ gap: 6 }}>
              {st.discovery_tags.map((t: string) => <span key={t} className="badge badge-accent">{t.replace(/_/g, ' ')}</span>)}
            </div>
            <div style={{ fontSize: 12 }}>
              <strong>Key Catalysts</strong>
              <ul style={{ margin: '4px 0 0', paddingLeft: 18, color: 'var(--text-secondary)' }}>
                {st.key_catalysts.map((c: string, i: number) => <li key={i}>{c}</li>)}
              </ul>
            </div>
            <div style={{ fontSize: 12 }}>
              <strong>Key Risks</strong>
              <ul style={{ margin: '4px 0 0', paddingLeft: 18, color: 'var(--text-secondary)' }}>
                {st.key_risks.map((c: string, i: number) => <li key={i}>{c}</li>)}
              </ul>
            </div>
            <div style={{ paddingTop: 8, borderTop: '1px solid var(--border)', fontSize: 11.5, color: 'var(--text-muted)' }}>
              Mgmt {st.management_quality_score}/100 · Governance {st.governance_score}/100 · ESG {st.sustainability_score}/100 · Beta {st.beta}
            </div>
          </div>
        </div>
      )}

      {tab === 'fundamentals' && latestFund && (
        <div className="stack">
          <div className="card">
            <div className="card-header">
              <div>
                <h2 className="card-title">Valuation, Ownership & Sector-Specific Ratios ({st.sector_template} Template)</h2>
                <p className="card-sub">Quality flags computed against cash-flow conversion, debt, pledge, and peer multiples</p>
              </div>
              <RatingBadge rating={latestFund.valuation_label} />
            </div>
            <div className="grid-5">
              {[
                ['P/E Ratio', `${latestFund.pe_ratio}x`, `5Y Avg ${latestFund.hist_5y_avg_pe}x`],
                ['Forward P/E', `${latestFund.forward_pe}x`, `PEG ${latestFund.peg_ratio}`],
                ['P/B Ratio', `${latestFund.pb_ratio}x`, `Div Yield ${latestFund.dividend_yield_pct}%`],
                ['ROE / ROCE', `${latestFund.roe_pct}%`, `ROCE ${latestFund.roce_pct}%`],
                ['D/E & Pledge', `${latestFund.debt_to_equity}x`, `Pledge ${latestFund.promoter_pledge_pct}%`],
              ].map(([lbl, v, sub]) => (
                <div key={lbl} className="kpi-card" style={{ padding: 11 }}>
                  <div className="kpi-label">{lbl}</div>
                  <div className="mono" style={{ fontSize: 17, fontWeight: 700 }}>{v}</div>
                  <div className="kpi-foot">{sub}</div>
                </div>
              ))}
            </div>
            <div className="row" style={{ marginTop: 12, gap: 6 }}>
              {Object.entries(latestFund.sector_specific_metrics || {}).map(([k, v]) => (
                <span key={k} className="badge badge-info mono">{k.replace(/_/g, ' ').toUpperCase()}: {String(v)}</span>
              ))}
              {(latestFund.quality_flags || []).map((f: string) => (
                <span key={f} className="badge badge-muted">{f.replace(/_/g, ' ')}</span>
              ))}
            </div>
          </div>

          <div className="grid-2">
            <div className="card">
              <h2 className="card-title" style={{ marginBottom: 10 }}>8-Quarter Revenue & Net Profit (₹ Cr)</h2>
              <div style={{ width: '100%', height: 240 }}>
                <ResponsiveContainer>
                  <BarChart data={data.fundamentals_history}>
                    <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="period" tick={{ fill: 'var(--text-muted)', fontSize: 10 }} />
                    <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 10 }} width={58} />
                    <Tooltip contentStyle={{ background: 'var(--bg-surface)', border: '1px solid var(--border)', borderRadius: 6, fontSize: 12 }} />
                    <Bar dataKey="revenue_cr" fill="#0ea5a4" name="Revenue (₹ Cr)" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="net_profit_cr" fill="#10b981" name="Net Profit (₹ Cr)" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
            <div className="card">
              <h2 className="card-title" style={{ marginBottom: 10 }}>Quarterly Financial Table</h2>
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr><th>Period</th><th>Rev (Cr)</th><th>YoY %</th><th>PAT (Cr)</th><th>EBITDA %</th><th>OCF (Cr)</th></tr>
                  </thead>
                  <tbody>
                    {data.fundamentals_history.slice().reverse().map((q: any) => (
                      <tr key={q.period}>
                        <td className="mono">{q.period}</td>
                        <td className="mono">{q.revenue_cr.toLocaleString('en-IN')}</td>
                        <td className={`mono ${q.revenue_growth_yoy >= 0 ? 'text-pos' : 'text-neg'}`}>{formatPct(q.revenue_growth_yoy)}</td>
                        <td className="mono">{q.net_profit_cr.toLocaleString('en-IN')}</td>
                        <td className="mono">{q.ebitda_margin_pct}%</td>
                        <td className="mono">{q.ocf_cr.toLocaleString('en-IN')}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === 'technicals' && (
        <div className="grid-2">
          <div className="card">
            <h2 className="card-title" style={{ marginBottom: 10 }}>Indicator Matrix ({horizonGroup} Settings)</h2>
            <div className="grid-3" style={{ gap: 8 }}>
              {[
                ['RSI', ind.rsi],
                ['Stoch RSI', ind.stoch_rsi],
                ['MACD / Sig', `${ind.macd} / ${ind.macd_signal}`],
                ['EMA 20 / 50', `${ind.ema_20} / ${ind.ema_50}`],
                ['EMA 100 / 200', `${ind.ema_100} / ${ind.ema_200}`],
                ['SMA 20 / 50', `${ind.sma_20} / ${ind.sma_50}`],
                ['SMA 100 / 200', `${ind.sma_100} / ${ind.sma_200}`],
                ['BB Low / High', `${ind.bb_lower} / ${ind.bb_upper}`],
                ['VWAP (20D)', ind.vwap_20],
                ['Supertrend', `${ind.supertrend_level} (${ind.supertrend_dir})`],
                ['ADX (+DI/-DI)', `${ind.adx} (${ind.plus_di}/${ind.minus_di})`],
                ['ATR (%)', `${ind.atr} (${ind.atr_pct}%)`],
                ['RS vs Nifty 60D', `${ind.relative_strength_60d}x`],
                ['Vol Ratio 20D', `${ind.volume_ratio_20d}x`],
                ['Avg Delivery 10D', `${ind.avg_delivery_pct_10d}%`],
              ].map(([k, v]) => (
                <div key={String(k)} style={{ padding: 8, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>
                  <div style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase' }}>{k}</div>
                  <div className="mono" style={{ fontSize: 12.5, fontWeight: 600 }}>{v}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="card stack" style={{ gap: 12 }}>
            <div>
              <h2 className="card-title">Signals & Candlestick Patterns</h2>
              <ul style={{ margin: '6px 0 0', paddingLeft: 18, fontSize: 12.5, color: 'var(--text-secondary)' }}>
                {(data.technicals?.signals || []).map((s: string, i: number) => <li key={i}>{s}</li>)}
              </ul>
              <div className="row" style={{ marginTop: 8, gap: 6 }}>
                {(data.technicals?.patterns || []).map((p: string) => <span key={p} className="badge badge-info">{p}</span>)}
              </div>
            </div>
            <div>
              <h2 className="card-title">Support / Resistance & Fibonacci (90D)</h2>
              <div className="grid-2" style={{ gap: 8, marginTop: 6, fontSize: 12 }}>
                <div style={{ padding: 8, background: 'var(--pos-soft)', borderRadius: 'var(--radius-sm)' }}>
                  <strong>Support:</strong> {(data.technicals?.support_levels || []).map((x: number) => formatINR(x, 1)).join(' · ')}
                </div>
                <div style={{ padding: 8, background: 'var(--neg-soft)', borderRadius: 'var(--radius-sm)' }}>
                  <strong>Resistance:</strong> {(data.technicals?.resistance_levels || []).map((x: number) => formatINR(x, 1)).join(' · ')}
                </div>
              </div>
              {ind.fibonacci && (
                <div className="row" style={{ marginTop: 8, gap: 6 }}>
                  {Object.entries(ind.fibonacci).map(([k, v]: any) => (
                    <span key={k} className="badge badge-muted mono">{k.replace('fib_', '')}: ₹{v}</span>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {tab === 'peers' && (
        <div className="grid-2">
          <div className="card">
            <h2 className="card-title" style={{ marginBottom: 10 }}>Sector Peer Comparison</h2>
            <table className="data-table">
              <thead><tr><th>Symbol</th><th>CMP</th><th>Fund</th><th>Tech</th><th>Overall</th></tr></thead>
              <tbody>
                {data.peers.map((p: any) => (
                  <tr key={p.symbol} className="clickable" onClick={() => setSymbol(p.symbol)}>
                    <td><div style={{ fontWeight: 600 }}>{p.symbol}</div><div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{p.name}</div></td>
                    <td className="mono">{formatINR(p.current_price, 1)}</td>
                    <td className="mono">{p.fundamental_score.toFixed(1)}</td>
                    <td className="mono">{p.technical_score.toFixed(1)}</td>
                    <td className="mono" style={{ fontWeight: 700 }}>{p.overall_quality_score.toFixed(1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="card">
            <h2 className="card-title" style={{ marginBottom: 10 }}>Related News & Disclosures</h2>
            <div className="stack" style={{ gap: 8 }}>
              {data.news.map((n: any) => (
                <div key={n.id} style={{ padding: 10, background: 'var(--bg-surface-alt)', borderRadius: 'var(--radius-sm)' }}>
                  <div className="between" style={{ marginBottom: 4 }}>
                    <RatingBadge rating={n.sentiment} />
                    <span style={{ fontSize: 10.5, color: 'var(--text-muted)' }}>{n.source}</span>
                  </div>
                  <div style={{ fontWeight: 600, fontSize: 12.5 }}>{n.title}</div>
                  <div style={{ fontSize: 11.5, color: 'var(--text-secondary)', marginTop: 2 }}>{n.summary}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

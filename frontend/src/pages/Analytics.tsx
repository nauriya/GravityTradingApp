import React, { useEffect, useState } from 'react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Play } from 'lucide-react';
import { api } from '../api';
import { formatINR, formatPct } from '../components/Badges';

export function Analytics() {
  const [data, setData] = useState<any>(null);
  const [backtests, setBacktests] = useState<any[]>([]);
  const [tab, setTab] = useState<'ai' | 'manual' | 'backtest'>('ai');
  const [btForm, setBtForm] = useState({
    name: '',
    strategy: 'EMA_CROSSOVER',
    horizon: '30D',
    sector_filter: 'ALL',
    stop_loss_pct: 6.0,
    target_pct: 14.0,
    slippage_bps: 10.0,
  });
  const [running, setRunning] = useState(false);

  const loadAll = () => {
    api.analytics().then(setData);
    api.backtests().then(setBacktests);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const runBt = async (e: React.FormEvent) => {
    e.preventDefault();
    setRunning(true);
    try {
      await api.runBacktest(btForm);
      const list = await api.backtests();
      setBacktests(list);
    } finally {
      setRunning(false);
    }
  };

  if (!data) return <div className="card text-muted">Loading performance analytics & self-evaluation metrics...</div>;

  const ai = data.ai_recommendation_analytics;
  const m = ai.metrics;
  const man = data.user_manual_portfolio_analytics;
  const latestBt = backtests[0];

  return (
    <div className="stack">
      <div className="tabs">
        <button className={`tab ${tab === 'ai' ? 'active' : ''}`} onClick={() => setTab('ai')}>AI Recommendation Performance</button>
        <button className={`tab ${tab === 'manual' ? 'active' : ''}`} onClick={() => setTab('manual')}>User-Entered Portfolio (Separate)</button>
        <button className={`tab ${tab === 'backtest' ? 'active' : ''}`} onClick={() => setTab('backtest')}>Backtesting & Paper Lab</button>
      </div>

      {tab === 'ai' && (
        <div className="stack">
          <div className="grid-5">
            <div className="kpi-card"><div className="kpi-label">Total / Active</div><div className="kpi-value">{ai.total} / {ai.active}</div><div className="kpi-foot">{ai.completed} completed · {ai.target_achievements} targets hit</div></div>
            <div className="kpi-card"><div className="kpi-label">Win Rate</div><div className="kpi-value text-pos">{m.win_rate_pct}%</div><div className="kpi-foot">SL hits: {ai.stop_loss_hits}</div></div>
            <div className="kpi-card"><div className="kpi-label">Avg Return</div><div className={`kpi-value ${m.avg_return_pct >= 0 ? 'text-pos' : 'text-neg'}`}>{formatPct(m.avg_return_pct, 2)}</div><div className="kpi-foot">Win {formatPct(m.avg_win_pct)} / Loss {formatPct(m.avg_loss_pct)}</div></div>
            <div className="kpi-card"><div className="kpi-label">Profit Factor</div><div className="kpi-value">{m.profit_factor}x</div><div className="kpi-foot">Planned Avg R:R {m.avg_rr_planned}x</div></div>
            <div className="kpi-card"><div className="kpi-label">Max Drawdown</div><div className="kpi-value text-neg">{formatPct(m.max_drawdown_pct)}</div><div className="kpi-foot">Avg holding {m.avg_holding_days}d</div></div>
          </div>

          <div className="grid-2">
            <div className="card">
              <h2 className="card-title" style={{ marginBottom: 10 }}>Performance by Investment Horizon</h2>
              <table className="data-table">
                <thead><tr><th>Horizon</th><th>Count</th><th>Win %</th><th>Avg Ret</th><th>PF</th></tr></thead>
                <tbody>
                  {ai.horizon_breakdown.map((h: any) => (
                    <tr key={h.horizon}>
                      <td className="mono">{h.horizon}</td>
                      <td className="mono">{h.count}</td>
                      <td className="mono text-pos">{h.win_rate_pct}%</td>
                      <td className={`mono ${h.avg_return_pct >= 0 ? 'text-pos' : 'text-neg'}`}>{formatPct(h.avg_return_pct)}</td>
                      <td className="mono">{h.profit_factor}x</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="card">
              <h2 className="card-title" style={{ marginBottom: 10 }}>Self-Evaluation & Bias Guards</h2>
              <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12.5, color: 'var(--text-secondary)', display: 'grid', gap: 6 }}>
                {data.self_evaluation.calibration_notes.map((c: string, i: number) => <li key={i}>{c}</li>)}
                {data.self_evaluation.bias_guards.map((c: string, i: number) => <li key={`b-${i}`}>{c}</li>)}
              </ul>
              <h3 style={{ fontSize: 12.5, marginTop: 14 }}>Paper Recommendations (Segregated)</h3>
              <div className="text-muted" style={{ fontSize: 12 }}>
                Tracked Paper Calls: <strong>{ai.paper_metrics.count}</strong> · Win Rate: <strong>{ai.paper_metrics.win_rate_pct}%</strong> · Avg Return: <strong>{formatPct(ai.paper_metrics.avg_return_pct)}</strong>
              </div>
            </div>
          </div>

          <div className="card">
            <h2 className="card-title" style={{ marginBottom: 10 }}>Performance by Sector</h2>
            <div className="table-wrap">
              <table className="data-table">
                <thead><tr><th>Sector</th><th>Recs</th><th>Win Rate</th><th>Avg Return</th><th>Profit Factor</th><th>Max DD</th></tr></thead>
                <tbody>
                  {ai.sector_breakdown.map((s: any) => (
                    <tr key={s.sector_name}>
                      <td style={{ fontWeight: 600 }}>{s.sector_name}</td>
                      <td className="mono">{s.count}</td>
                      <td className="mono">{s.win_rate_pct}%</td>
                      <td className={`mono ${s.avg_return_pct >= 0 ? 'text-pos' : 'text-neg'}`}>{formatPct(s.avg_return_pct, 2)}</td>
                      <td className="mono">{s.profit_factor}x</td>
                      <td className="mono text-neg">{formatPct(s.max_drawdown_pct)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === 'manual' && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">User-Entered Manual Portfolio Performance</h2>
              <p className="card-sub">{man.note}</p>
            </div>
          </div>
          <div className="grid-4">
            <div className="kpi-card"><div className="kpi-label">Entered Stocks</div><div className="kpi-value">{man.active_stock_count}</div></div>
            <div className="kpi-card"><div className="kpi-label">Invested Capital</div><div className="kpi-value">{formatINR(man.total_invested_inr)}</div></div>
            <div className="kpi-card"><div className="kpi-label">Current Value</div><div className="kpi-value">{formatINR(man.total_current_value_inr)}</div></div>
            <div className="kpi-card"><div className="kpi-label">Unrealised / Realised</div><div className="kpi-value" style={{ fontSize: 16 }}>{formatINR(man.total_unrealised_pnl_inr)} / {formatINR(man.total_realised_pnl_inr)}</div></div>
          </div>
        </div>
      )}

      {tab === 'backtest' && (
        <div className="stack">
          <form className="card" onSubmit={runBt}>
            <div className="card-header">
              <div>
                <h2 className="card-title">Run Realistic Paper Backtest</h2>
                <p className="card-sub">Next-bar open execution (zero look-ahead bias) with Indian delivery STT, brokerage, GST, stamp duty & slippage</p>
              </div>
              <button type="submit" className="btn btn-primary btn-sm" disabled={running}>
                <Play size={13} /> {running ? 'Simulating...' : 'Run Backtest'}
              </button>
            </div>
            <div className="grid-5">
              <div className="field">
                <label>Strategy</label>
                <select className="select" value={btForm.strategy} onChange={(e) => setBtForm({ ...btForm, strategy: e.target.value })}>
                  <option value="EMA_CROSSOVER">EMA 20/50 Crossover</option>
                  <option value="RSI_MEAN_REVERSION">RSI Mean Reversion</option>
                  <option value="BREAKOUT_MOMENTUM">20D High Breakout</option>
                  <option value="SUPERTREND_TREND">Trend Pullback</option>
                </select>
              </div>
              <div className="field">
                <label>Horizon</label>
                <select className="select" value={btForm.horizon} onChange={(e) => setBtForm({ ...btForm, horizon: e.target.value })}>
                  {['15D', '30D', '45D', '60D', '90D'].map((h) => <option key={h} value={h}>{h}</option>)}
                </select>
              </div>
              <div className="field">
                <label>Stop-Loss (%)</label>
                <input className="input mono" type="number" step="0.5" value={btForm.stop_loss_pct} onChange={(e) => setBtForm({ ...btForm, stop_loss_pct: Number(e.target.value) })} />
              </div>
              <div className="field">
                <label>Target (%)</label>
                <input className="input mono" type="number" step="0.5" value={btForm.target_pct} onChange={(e) => setBtForm({ ...btForm, target_pct: Number(e.target.value) })} />
              </div>
              <div className="field">
                <label>Slippage (bps)</label>
                <input className="input mono" type="number" step="1" value={btForm.slippage_bps} onChange={(e) => setBtForm({ ...btForm, slippage_bps: Number(e.target.value) })} />
              </div>
            </div>
          </form>

          {latestBt && (
            <div className="card">
              <div className="card-header">
                <div>
                  <h2 className="card-title">{latestBt.name} <span className="badge badge-info" style={{ marginLeft: 6 }}>PAPER SIMULATION</span></h2>
                  <p className="card-sub">Total Trades: {latestBt.total_trades} · Est. Costs (STT/Fees/Slippage): {formatINR(latestBt.total_costs_inr)} · Roundtrip cost: {latestBt.params.roundtrip_cost_pct}%</p>
                </div>
                <div className="row" style={{ gap: 14 }}>
                  <div className="mono"><strong>{formatPct(latestBt.total_return_pct, 2)}</strong> Return</div>
                  <div className="mono"><strong>{latestBt.win_rate_pct}%</strong> Win</div>
                  <div className="mono text-neg"><strong>{formatPct(latestBt.max_drawdown_pct)}</strong> Max DD</div>
                  <div className="mono"><strong>{latestBt.profit_factor}x</strong> PF</div>
                </div>
              </div>
              <div style={{ width: '100%', height: 240 }}>
                <ResponsiveContainer>
                  <LineChart data={latestBt.equity_curve}>
                    <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="date" tick={{ fill: 'var(--text-muted)', fontSize: 10 }} minTickGap={25} />
                    <YAxis domain={['auto', 'auto']} tick={{ fill: 'var(--text-muted)', fontSize: 10 }} width={70} />
                    <Tooltip contentStyle={{ background: 'var(--bg-surface)', border: '1px solid var(--border)', borderRadius: 6, fontSize: 12 }} />
                    <Line type="monotone" dataKey="equity" stroke="#0ea5a4" strokeWidth={2} dot={false} name="Equity (₹)" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          <div className="card">
            <h2 className="card-title" style={{ marginBottom: 10 }}>Saved Paper Backtest Runs</h2>
            <table className="data-table">
              <thead><tr><th>Name</th><th>Strategy</th><th>Trades</th><th>Net Return</th><th>Win %</th><th>Max DD</th><th>PF</th><th>Costs</th></tr></thead>
              <tbody>
                {backtests.map((b) => (
                  <tr key={b.id}>
                    <td style={{ fontWeight: 600 }}>{b.name}</td>
                    <td className="mono" style={{ fontSize: 11.5 }}>{b.strategy}</td>
                    <td className="mono">{b.total_trades}</td>
                    <td className={`mono ${b.total_return_pct >= 0 ? 'text-pos' : 'text-neg'}`}>{formatPct(b.total_return_pct, 2)}</td>
                    <td className="mono">{b.win_rate_pct}%</td>
                    <td className="mono text-neg">{formatPct(b.max_drawdown_pct)}</td>
                    <td className="mono">{b.profit_factor}x</td>
                    <td className="mono">{formatINR(b.total_costs_inr)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

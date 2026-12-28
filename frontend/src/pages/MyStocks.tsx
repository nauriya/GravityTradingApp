import React, { useEffect, useState } from 'react';
import { Plus, RefreshCw, ShieldCheck, Trash2 } from 'lucide-react';
import { api } from '../api';
import { formatINR, formatPct, RatingBadge } from '../components/Badges';

export function MyStocks() {
  const [data, setData] = useState<any>(null);
  const [catalog, setCatalog] = useState<any[]>([]);
  const [showAdd, setShowAdd] = useState(false);
  const [exitLot, setExitLot] = useState<any>(null);
  const [evaluating, setEvaluating] = useState(false);
  const [form, setForm] = useState({
    symbol: 'HDFCBANK',
    stock_name: 'HDFC Bank Ltd',
    purchase_date: new Date().toISOString().slice(0, 10),
    purchase_price: '',
    quantity: '',
    investment_horizon: 'LONG_TERM',
    notes: '',
  });
  const [exitForm, setExitForm] = useState({
    exit_date: new Date().toISOString().slice(0, 10),
    exit_price: '',
    quantity: '',
    notes: '',
  });
  const [error, setError] = useState('');

  const load = () => {
    api.myStocks().then(setData);
  };

  useEffect(() => {
    load();
    api.stocks().then(setCatalog);
  }, []);

  const handleSymbolPick = (sym: string) => {
    const found = catalog.find((s) => s.symbol === sym);
    setForm({
      ...form,
      symbol: sym,
      stock_name: found ? found.name : form.stock_name,
      purchase_price: found ? String(found.current_price) : form.purchase_price,
    });
  };

  const handleAddLot = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await api.addManualLot({
        ...form,
        purchase_price: Number(form.purchase_price),
        quantity: Number(form.quantity),
      });
      setShowAdd(false);
      setForm({ ...form, quantity: '', notes: '' });
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleExit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await api.recordManualExit(exitLot.id, {
        ...exitForm,
        exit_price: Number(exitForm.exit_price),
        quantity: Number(exitForm.quantity),
      });
      setExitLot(null);
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleEvaluateAll = async () => {
    setEvaluating(true);
    try {
      await api.evaluateMyStocks();
      load();
    } finally {
      setEvaluating(false);
    }
  };

  const handleDeleteLot = async (lotId: number) => {
    await api.deleteManualLot(lotId);
    load();
  };

  if (!data) return <div className="card text-muted">Loading manual holdings ledger...</div>;

  return (
    <div className="stack">
      <div className="notice-bar">
        <div className="row">
          <ShieldCheck size={15} className="text-pos" />
          <span><strong>Strictly Manual Entry:</strong> No broker connection, no credentials stored, zero auto-discovered transactions. AI independently evaluates every stock you log.</span>
        </div>
        <div className="row">
          <button className="btn btn-sm" onClick={handleEvaluateAll} disabled={evaluating || data.active_stock_count === 0}>
            <RefreshCw size={13} /> {evaluating ? 'Evaluating...' : 'Re-evaluate All'}
          </button>
          <button id="btn-open-add-lot" className="btn btn-primary btn-sm" onClick={() => setShowAdd(!showAdd)}>
            <Plus size={13} /> Add Purchased Stock
          </button>
        </div>
      </div>

      {error && <div className="card text-neg" style={{ padding: '10px 14px' }}>{error}</div>}

      {/* KPI Summary */}
      <div className="grid-4">
        <div className="kpi-card">
          <div className="kpi-label">Entered Stocks</div>
          <div className="kpi-value">{data.active_stock_count}</div>
          <div className="kpi-foot">Manual holdings only</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Total Invested</div>
          <div className="kpi-value">{formatINR(data.total_invested_inr)}</div>
          <div className="kpi-foot">Weighted cost basis</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Current Market Value</div>
          <div className="kpi-value">{formatINR(data.total_current_value_inr)}</div>
          <div className={`kpi-foot mono ${data.total_unrealised_pnl_inr >= 0 ? 'text-pos' : 'text-neg'}`}>
            Unrealised: {formatINR(data.total_unrealised_pnl_inr)} ({formatPct(data.total_unrealised_pnl_pct)})
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Realised P&L</div>
          <div className={`kpi-value ${data.total_realised_pnl_inr >= 0 ? 'text-pos' : 'text-neg'}`}>
            {formatINR(data.total_realised_pnl_inr)}
          </div>
          <div className="kpi-foot">From manually logged exits</div>
        </div>
      </div>

      {/* Add Manual Lot Form */}
      {showAdd && (
        <form className="card" onSubmit={handleAddLot}>
          <div className="card-header">
            <h2 className="card-title">Manually Log a Purchased Stock Lot</h2>
            <button type="button" className="btn btn-sm" onClick={() => setShowAdd(false)}>Cancel</button>
          </div>
          <div className="grid-4">
            <div className="field">
              <label>Quick Pick NSE Symbol</label>
              <select className="select" value={form.symbol} onChange={(e) => handleSymbolPick(e.target.value)}>
                {catalog.map((s) => <option key={s.symbol} value={s.symbol}>{s.symbol} ({formatINR(s.current_price, 1)})</option>)}
              </select>
            </div>
            <div className="field">
              <label>Stock Name</label>
              <input className="input" id="lot-name" required value={form.stock_name} onChange={(e) => setForm({ ...form, stock_name: e.target.value })} />
            </div>
            <div className="field">
              <label>Purchase Date</label>
              <input className="input" id="lot-date" type="date" required value={form.purchase_date} onChange={(e) => setForm({ ...form, purchase_date: e.target.value })} />
            </div>
            <div className="field">
              <label>Purchase Price (₹)</label>
              <input className="input mono" id="lot-price" type="number" step="0.05" min="0.05" required value={form.purchase_price} onChange={(e) => setForm({ ...form, purchase_price: e.target.value })} placeholder="e.g. 1650" />
            </div>
            <div className="field">
              <label>Quantity</label>
              <input className="input mono" id="lot-qty" type="number" step="0.01" min="0.01" required value={form.quantity} onChange={(e) => setForm({ ...form, quantity: e.target.value })} placeholder="e.g. 20" />
            </div>
            <div className="field">
              <label>Investment Horizon</label>
              <select className="select" value={form.investment_horizon} onChange={(e) => setForm({ ...form, investment_horizon: e.target.value })}>
                {['5D', '15D', '30D', '45D', '60D', '90D', '180D', '1Y', 'LONG_TERM'].map((h) => <option key={h} value={h}>{h}</option>)}
              </select>
            </div>
            <div className="field" style={{ gridColumn: 'span 2' }}>
              <label>Thesis / Notes (Optional)</label>
              <input className="input" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} placeholder="Why did you enter this position?" />
            </div>
          </div>
          <div style={{ marginTop: 14, display: 'flex', justifyContent: 'flex-end' }}>
            <button id="btn-submit-lot" type="submit" className="btn btn-primary">Record Manual Purchase & Evaluate</button>
          </div>
        </form>
      )}

      {/* Sector Exposure Bar */}
      {Object.keys(data.sector_exposure || {}).length > 0 && (
        <div className="card">
          <h2 className="card-title" style={{ marginBottom: 10 }}>Sector Exposure Concentration</h2>
          <div className="grid-4">
            {Object.entries(data.sector_exposure).map(([sec, info]: any) => (
              <div key={sec} style={{ padding: 10, borderRadius: 'var(--radius-sm)', background: info.over_limit ? 'var(--warn-soft)' : 'var(--bg-surface-alt)', border: '1px solid var(--border)' }}>
                <div style={{ fontSize: 11.5, fontWeight: 600 }}>{sec}</div>
                <div className="between" style={{ marginTop: 4 }}>
                  <span className="mono" style={{ fontSize: 15, fontWeight: 700 }}>{info.weight_pct.toFixed(1)}%</span>
                  {info.over_limit ? <span className="badge badge-warn">OVER LIMIT</span> : <span className="badge badge-muted">{formatINR(info.value)}</span>}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Holdings Table */}
      {data.holdings.length === 0 ? (
        <div className="card empty-state">
          <h3>Your MY STOCKS Ledger Is Empty</h3>
          <p style={{ maxWidth: 520, margin: '0 auto 14px', fontSize: 13 }}>
            Because Gravity is strictly advisory-only and never connects to a broker, it never assumes you bought any AI recommendation. Click <strong>Add Purchased Stock</strong> to log real holdings with multiple lots, weighted average pricing, and independent AI HOLD / SELL monitoring.
          </p>
          <button className="btn btn-primary" onClick={() => setShowAdd(true)}><Plus size={14} /> Add First Manual Holding</button>
        </div>
      ) : (
        <div className="stack">
          {data.holdings.map((h: any) => (
            <div className="card" key={h.symbol}>
              <div className="between" style={{ marginBottom: 10 }}>
                <div>
                  <div className="row" style={{ gap: 8 }}>
                    <h3 style={{ margin: 0, fontSize: 15.5 }}>{h.symbol} — {h.stock_name}</h3>
                    <span className="badge badge-muted">{h.sector_name}</span>
                    {h.ai_evaluation && <RatingBadge rating={h.ai_evaluation.ai_action} />}
                    {h.ai_evaluation && <RatingBadge rating={h.ai_evaluation.thesis_status} />}
                  </div>
                  <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 3 }}>
                    Qty: <strong>{h.remaining_quantity}</strong> · Weighted Avg: <span className="mono">{formatINR(h.weighted_avg_price, 2)}</span> · CMP: <span className="mono">{formatINR(h.current_price, 2)}</span> · Holding {h.holding_days}d
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div className={`mono ${h.unrealised_pnl >= 0 ? 'text-pos' : 'text-neg'}`} style={{ fontSize: 16, fontWeight: 700 }}>
                    {formatINR(h.unrealised_pnl)} ({formatPct(h.unrealised_pnl_pct)})
                  </div>
                  {h.realised_pnl !== 0 && <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Realised: {formatINR(h.realised_pnl)}</div>}
                </div>
              </div>

              {h.ai_evaluation && (
                <div style={{ padding: 11, borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-alt)', fontSize: 12.5, marginBottom: 10 }}>
                  <div className="between" style={{ marginBottom: 4 }}>
                    <strong>Independent AI Assessment</strong>
                    <span className="mono" style={{ fontSize: 11.5 }}>Suggested SL: <strong className="text-neg">{formatINR(h.ai_evaluation.suggested_stop_loss, 1)}</strong></span>
                  </div>
                  <div style={{ color: 'var(--text-secondary)' }}>{h.ai_evaluation.rationale}</div>
                  {h.ai_evaluation.concentration_warning && (
                    <div className="text-warn" style={{ marginTop: 4, fontSize: 11.5 }}>{h.ai_evaluation.concentration_warning}</div>
                  )}
                </div>
              )}

              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Lot Date</th>
                      <th>Buy Price</th>
                      <th>Original Qty</th>
                      <th>Remaining Qty</th>
                      <th>Horizon</th>
                      <th>Notes</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {h.lots.map((l: any) => (
                      <tr key={l.id}>
                        <td className="mono">{l.purchase_date}</td>
                        <td className="mono">{formatINR(l.purchase_price, 2)}</td>
                        <td className="mono">{l.quantity}</td>
                        <td className="mono">{l.remaining_quantity}</td>
                        <td>{l.investment_horizon}</td>
                        <td style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>{l.notes || '—'}</td>
                        <td>
                          <div className="row" style={{ gap: 6 }}>
                            {l.remaining_quantity > 0 && (
                              <button className="btn btn-sm" onClick={() => { setExitLot(l); setExitForm({ ...exitForm, exit_price: String(h.current_price), quantity: String(Math.min(l.remaining_quantity, Math.max(1, Math.floor(l.remaining_quantity / 2)))) }); }}>
                                Log Partial Exit
                              </button>
                            )}
                            <button className="btn btn-sm btn-danger" onClick={() => handleDeleteLot(l.id)} aria-label="Delete lot">
                              <Trash2 size={12} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Partial Exit Modal */}
      {exitLot && (
        <div className="drawer-backdrop" onClick={() => setExitLot(null)}>
          <div className="drawer-panel" style={{ maxWidth: 440 }} onClick={(e) => e.stopPropagation()}>
            <h2 style={{ marginTop: 0 }}>Log Manual Partial / Full Sale</h2>
            <p className="text-muted" style={{ fontSize: 12.5 }}>Lot purchased {exitLot.purchase_date} at {formatINR(exitLot.purchase_price, 2)} ({exitLot.remaining_quantity} remaining).</p>
            <form className="stack" onSubmit={handleExit}>
              <div className="field">
                <label>Exit Date</label>
                <input className="input" type="date" required value={exitForm.exit_date} onChange={(e) => setExitForm({ ...exitForm, exit_date: e.target.value })} />
              </div>
              <div className="field">
                <label>Exit Price (₹)</label>
                <input className="input mono" type="number" step="0.05" required value={exitForm.exit_price} onChange={(e) => setExitForm({ ...exitForm, exit_price: e.target.value })} />
              </div>
              <div className="field">
                <label>Quantity Sold (max {exitLot.remaining_quantity})</label>
                <input className="input mono" type="number" step="0.01" max={exitLot.remaining_quantity} required value={exitForm.quantity} onChange={(e) => setExitForm({ ...exitForm, quantity: e.target.value })} />
              </div>
              <div className="field">
                <label>Notes</label>
                <input className="input" value={exitForm.notes} onChange={(e) => setExitForm({ ...exitForm, notes: e.target.value })} />
              </div>
              <div className="row" style={{ justifyContent: 'flex-end' }}>
                <button type="button" className="btn" onClick={() => setExitLot(null)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Save Manual Exit</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

import React, { useEffect, useState } from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { api } from '../api';
import type { NavPage } from '../types';
import { formatINR, formatPct, HorizonBadge } from '../components/Badges';

interface Props {
  onNavigate: (page: NavPage, symbol?: string) => void;
}

export function Watchlist({ onNavigate }: Props) {
  const [items, setItems] = useState<any[]>([]);
  const [catalog, setCatalog] = useState<any[]>([]);
  const [symbol, setSymbol] = useState('KAYNES');
  const [target, setTarget] = useState('');
  const [horizon, setHorizon] = useState('90D');
  const [notes, setNotes] = useState('');

  const load = () => api.watchlist().then(setItems);

  useEffect(() => {
    load();
    api.stocks().then(setCatalog);
  }, []);

  const add = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.addWatchlist({ symbol, target_entry_price: target ? Number(target) : null, horizon, notes });
    setTarget('');
    setNotes('');
    load();
  };

  return (
    <div className="stack">
      <form className="card" onSubmit={add}>
        <div className="card-header">
          <h2 className="card-title">Add Symbol to Watchlist (Non-Purchased Monitoring)</h2>
        </div>
        <div className="grid-5">
          <div className="field">
            <label>Symbol</label>
            <select className="select" value={symbol} onChange={(e) => setSymbol(e.target.value)}>
              {catalog.map((s) => <option key={s.symbol} value={s.symbol}>{s.symbol}</option>)}
            </select>
          </div>
          <div className="field">
            <label>Target Entry (₹)</label>
            <input className="input mono" type="number" step="0.5" value={target} onChange={(e) => setTarget(e.target.value)} placeholder="Optional" />
          </div>
          <div className="field">
            <label>Horizon</label>
            <select className="select" value={horizon} onChange={(e) => setHorizon(e.target.value)}>
              {['5D', '15D', '30D', '45D', '60D', '90D', '180D', '1Y', 'LONG_TERM'].map((h) => <option key={h} value={h}>{h}</option>)}
            </select>
          </div>
          <div className="field">
            <label>Notes</label>
            <input className="input" value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Trigger to watch" />
          </div>
          <div className="field" style={{ justifyContent: 'flex-end' }}>
            <button type="submit" className="btn btn-primary"><Plus size={13} /> Add Watch</button>
          </div>
        </div>
      </form>

      <div className="card">
        <div className="table-wrap">
          <table className="data-table">
            <thead><tr><th>Symbol</th><th>Sector</th><th>CMP</th><th>Target Entry</th><th>Gap</th><th>Horizon</th><th>Fund / Tech</th><th>Notes</th><th></th></tr></thead>
            <tbody>
              {items.map((w) => (
                <tr key={w.id} className="clickable" onClick={() => onNavigate('research', w.symbol)}>
                  <td><div style={{ fontWeight: 600 }}>{w.symbol}</div><div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{w.name}</div></td>
                  <td style={{ fontSize: 12 }}>{w.sector_name}</td>
                  <td className="mono">{formatINR(w.current_price, 1)} <span className={w.day_change_pct >= 0 ? 'text-pos' : 'text-neg'} style={{ fontSize: 10.5 }}>{formatPct(w.day_change_pct)}</span></td>
                  <td className="mono">{w.target_entry_price ? formatINR(w.target_entry_price, 1) : '—'}</td>
                  <td className="mono">{w.distance_to_entry_pct !== null ? `${w.distance_to_entry_pct > 0 ? '+' : ''}${w.distance_to_entry_pct}%` : '—'}</td>
                  <td><HorizonBadge horizon={w.horizon} /></td>
                  <td className="mono">{w.fundamental_score?.toFixed(1) ?? '-'} / {w.technical_score?.toFixed(1) ?? '-'}</td>
                  <td style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>{w.notes || '—'}</td>
                  <td onClick={(e) => e.stopPropagation()}>
                    <button className="btn btn-sm btn-danger" onClick={() => api.deleteWatchlist(w.id).then(load)}><Trash2 size={12} /></button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

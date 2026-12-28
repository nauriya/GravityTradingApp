export function formatINR(val: number | undefined | null, decimals = 0): string {
  if (val === undefined || val === null || Number.isNaN(val)) return '₹0';
  return `₹${val.toLocaleString('en-IN', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}`;
}

export function formatPct(val: number | undefined | null, decimals = 1): string {
  if (val === undefined || val === null || Number.isNaN(val)) return '0.0%';
  return `${val > 0 ? '+' : ''}${val.toFixed(decimals)}%`;
}

export function ScoreBar({ score }: { score: number }) {
  const color = score >= 75 ? 'var(--pos)' : score >= 60 ? 'var(--accent)' : score >= 48 ? 'var(--warn)' : 'var(--neg)';
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
      <div className="score-bar" style={{ flex: 1 }}>
        <div className="score-bar-fill" style={{ width: `${Math.max(4, Math.min(100, score))}%`, background: color }} />
      </div>
      <span className="mono" style={{ fontSize: 11.5, fontWeight: 600, minWidth: 32, textAlign: 'right' }}>{score.toFixed(1)}</span>
    </div>
  );
}

export function RatingBadge({ rating }: { rating: string }) {
  const r = (rating || '').toUpperCase();
  let cls = 'badge-muted';
  if (['STRONG BUY', 'STRONG OVERWEIGHT', 'BUY', 'OVERWEIGHT', 'POSITIVE', 'BULLISH', 'UNDERVALUED', 'INTACT', 'STRENGTHENING', 'CONFIRMED', 'LEADING', 'TARGET_1_HIT', 'TARGET_2_HIT'].includes(r)) {
    cls = 'badge-pos';
  } else if (['WATCHLIST', 'HOLD', 'NEUTRAL', 'FAIR', 'HOLD WITH REVISED STOP-LOSS', 'IMPROVING', 'EMERGING_RISK', 'MIXED', 'MODERATE', 'SIDEWAYS', 'STRETCHED'].includes(r)) {
    cls = 'badge-warn';
  } else if (['SELL', 'AVOID', 'UNDERWEIGHT', 'NEGATIVE', 'BEARISH', 'EXPENSIVE', 'SL_HIT', 'BROKEN', 'LAGGING', 'HIGH', 'PARTIAL PROFIT BOOKING', 'AVOID ADDITIONAL PURCHASES'].includes(r)) {
    cls = 'badge-neg';
  } else if (['SPECULATIVE', 'WEAKENING', 'DEMO_BASELINE', 'ACTIVE', 'REASSESS'].includes(r)) {
    cls = 'badge-info';
  }
  return <span className={`badge ${cls}`}>{r.replace(/_/g, ' ')}</span>;
}

export function HorizonBadge({ horizon }: { horizon: string }) {
  return <span className="badge badge-accent mono">{horizon.replace('_', ' ')}</span>;
}

export function ProvenancePill({ status }: { status?: string }) {
  const label = status === 'LIVE' ? 'Live Feed' : status === 'DELAYED' ? 'Delayed Feed' : 'Baseline Ref';
  const cls = status === 'LIVE' ? 'badge-pos' : 'badge-muted';
  return <span className={`badge ${cls}`}>{label}</span>;
}

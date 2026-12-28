import { Menu, Moon, RefreshCw, Sun } from 'lucide-react';
import type { NavPage } from '../types';
import { ProvenancePill } from './Badges';

const PAGE_TITLES: Record<NavPage, string> = {
  dashboard: 'Executive Dashboard',
  market: 'Market, Macro & Geopolitical Intelligence',
  sectors: 'Sector Intelligence & Rotation',
  'sector-recs': 'Sector-Wise Recommendations',
  'stock-recs': 'AI Stock Recommendations',
  'my-stocks': 'MY STOCKS — Manual Holdings Monitor',
  research: 'Stock Research Workbench',
  chat: 'AI Research Assistant',
  analytics: 'Analytics, Self-Evaluation & Backtesting',
  watchlist: 'Watchlist',
  alerts: 'Alerts & Daily Briefings',
  settings: 'Settings & Operational Boundary',
};

interface TopBarProps {
  page: NavPage;
  theme: 'dark' | 'light';
  onToggleTheme: () => void;
  onOpenMenu: () => void;
  onRunMonitor: () => void;
  monitoring: boolean;
}

export function TopBar({ page, theme, onToggleTheme, onOpenMenu, onRunMonitor, monitoring }: TopBarProps) {
  return (
    <header className="topbar">
      <div className="topbar-left">
        <button className="mobile-menu-btn" onClick={onOpenMenu} aria-label="Toggle menu">
          <Menu size={18} />
        </button>
        <div>
          <h1 className="page-title">{PAGE_TITLES[page]}</h1>
        </div>
        <div className="topbar-meta" style={{ marginLeft: 8 }}>
          <span className="badge badge-muted">INDIA (NSE/BSE)</span>
          <ProvenancePill status="DEMO_BASELINE" />
        </div>
      </div>

      <div className="topbar-right">
        <button id="btn-run-monitor" className="btn btn-sm" onClick={onRunMonitor} disabled={monitoring}>
          <RefreshCw size={13} className={monitoring ? 'spin' : ''} />
          {monitoring ? 'Scanning...' : 'Run Monitoring Check'}
        </button>
        <button id="btn-toggle-theme" className="btn btn-sm" onClick={onToggleTheme} aria-label="Toggle theme">
          {theme === 'dark' ? <Sun size={14} /> : <Moon size={14} />}
          {theme === 'dark' ? 'Light' : 'Dark'}
        </button>
      </div>
    </header>
  );
}

import React from 'react';
import {
  Activity,
  BarChart3,
  Bell,
  Bookmark,
  Briefcase,
  Compass,
  Globe,
  LayoutDashboard,
  Layers,
  MessageSquare,
  Search,
  Settings,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react';
import type { NavPage } from '../types';

interface SidebarProps {
  active: NavPage;
  onSelect: (p: NavPage) => void;
  unreadAlerts: number;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

const GROUPS: { label: string; items: { id: NavPage; label: string; icon: React.ReactNode }[] }[] = [
  {
    label: 'Overview & Macro',
    items: [
      { id: 'dashboard', label: 'Executive Dashboard', icon: <LayoutDashboard size={15} /> },
      { id: 'market', label: 'Market Intelligence', icon: <Globe size={15} /> },
    ],
  },
  {
    label: 'Sector Strategy',
    items: [
      { id: 'sectors', label: 'Sector Intelligence', icon: <Layers size={15} /> },
      { id: 'sector-recs', label: 'Sector Recommendations', icon: <Compass size={15} /> },
    ],
  },
  {
    label: 'Equity Intelligence',
    items: [
      { id: 'stock-recs', label: 'Stock Recommendations', icon: <TrendingUp size={15} /> },
      { id: 'my-stocks', label: 'My Stocks', icon: <Briefcase size={15} /> },
      { id: 'research', label: 'Stock Research', icon: <Search size={15} /> },
      { id: 'chat', label: 'AI Chat', icon: <MessageSquare size={15} /> },
    ],
  },
  {
    label: 'Performance & Ops',
    items: [
      { id: 'analytics', label: 'Analytics & Backtest', icon: <BarChart3 size={15} /> },
      { id: 'watchlist', label: 'Watchlist', icon: <Bookmark size={15} /> },
      { id: 'alerts', label: 'Alerts & Briefings', icon: <Bell size={15} /> },
      { id: 'settings', label: 'Settings', icon: <Settings size={15} /> },
    ],
  },
];

export function Sidebar({ active, onSelect, unreadAlerts, mobileOpen, onCloseMobile }: SidebarProps) {
  return (
    <aside className={`sidebar ${mobileOpen ? 'open' : ''}`}>
      <div className="brand-area">
        <div className="brand-mark">G</div>
        <div>
          <div className="brand-title">Gravity Intel</div>
          <div className="brand-sub">NSE / BSE Research</div>
        </div>
      </div>

      <div style={{ paddingBottom: 12 }}>
        {GROUPS.map((g) => (
          <div className="nav-section" key={g.label}>
            <div className="nav-group-label">{g.label}</div>
            {g.items.map((it) => (
              <button
                key={it.id}
                id={`nav-${it.id}`}
                className={`nav-item ${active === it.id ? 'active' : ''}`}
                onClick={() => {
                  onSelect(it.id);
                  onCloseMobile();
                }}
              >
                <span className="nav-item-left">
                  {it.icon}
                  <span>{it.label}</span>
                </span>
                {it.id === 'alerts' && unreadAlerts > 0 && (
                  <span className="nav-badge">{unreadAlerts}</span>
                )}
              </button>
            ))}
          </div>
        ))}
      </div>

      <div className="sidebar-footer">
        <div className="advisory-box">
          <strong>
            <ShieldCheck size={13} /> Advisory-Only Mode
          </strong>
          No broker login, no trade execution, no automatic purchases.
          <div style={{ marginTop: 5, display: 'flex', alignItems: 'center', gap: 5 }}>
            <Activity size={11} /> 6 Intelligence Engines Active
          </div>
        </div>
      </div>
    </aside>
  );
}

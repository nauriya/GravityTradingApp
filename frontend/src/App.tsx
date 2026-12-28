import { useEffect, useState } from 'react';
import { api } from './api';
import { Sidebar } from './components/Sidebar';
import { TopBar } from './components/TopBar';
import { AIChat } from './pages/AIChat';
import { Alerts } from './pages/Alerts';
import { Analytics } from './pages/Analytics';
import { ExecutiveDashboard } from './pages/ExecutiveDashboard';
import { MarketIntelligence } from './pages/MarketIntelligence';
import { MyStocks } from './pages/MyStocks';
import { SectorIntelligence } from './pages/SectorIntelligence';
import { SectorRecommendations } from './pages/SectorRecommendations';
import { Settings } from './pages/Settings';
import { StockRecommendations } from './pages/StockRecommendations';
import { StockResearch } from './pages/StockResearch';
import { Watchlist } from './pages/Watchlist';
import type { NavPage } from './types';

export default function App() {
  const [page, setPage] = useState<NavPage>('dashboard');
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');
  const [mobileOpen, setMobileOpen] = useState(false);
  const [researchSymbol, setResearchSymbol] = useState('ICICIBANK');
  const [sectorSlug, setSectorSlug] = useState<string | undefined>(undefined);
  const [unreadAlerts, setUnreadAlerts] = useState(0);
  const [monitoring, setMonitoring] = useState(false);
  const [toast, setToast] = useState('');
  const [refreshTick, setRefreshTick] = useState(0);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  const loadUnread = () => {
    api.alerts()
      .then((d) => setUnreadAlerts(d.alerts.filter((a: any) => !a.is_read).length))
      .catch(() => {});
  };

  useEffect(() => {
    loadUnread();
  }, []);

  const navigate = (p: NavPage, symbol?: string, slug?: string) => {
    if (symbol) setResearchSymbol(symbol);
    if (slug) setSectorSlug(slug);
    setPage(p);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleRunMonitor = async () => {
    setMonitoring(true);
    try {
      const res = await api.runMonitoring();
      setToast(`Monitored ${res.checked_recommendations} active calls · ${res.events_recorded} immutable events · ${res.new_alerts} new alerts`);
      setTimeout(() => setToast(''), 4500);
      setRefreshTick((t) => t + 1);
      loadUnread();
    } finally {
      setMonitoring(false);
    }
  };

  return (
    <div className="app-shell">
      <Sidebar
        active={page}
        onSelect={(p) => navigate(p)}
        unreadAlerts={unreadAlerts}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="main-area">
        <TopBar
          page={page}
          theme={theme}
          onToggleTheme={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
          onOpenMenu={() => setMobileOpen(!mobileOpen)}
          onRunMonitor={handleRunMonitor}
          monitoring={monitoring}
        />

        {toast && (
          <div style={{ padding: '8px 22px', background: 'var(--accent-soft)', color: 'var(--accent)', fontSize: 12, fontWeight: 500, borderBottom: '1px solid var(--border)' }}>
            {toast}
          </div>
        )}

        <main className="content">
          {page === 'dashboard' && <ExecutiveDashboard onNavigate={navigate} refreshTick={refreshTick} />}
          {page === 'market' && <MarketIntelligence />}
          {page === 'sectors' && <SectorIntelligence initialSlug={sectorSlug} onNavigate={navigate} />}
          {page === 'sector-recs' && <SectorRecommendations onNavigate={navigate} />}
          {page === 'stock-recs' && <StockRecommendations onNavigate={navigate} />}
          {page === 'my-stocks' && <MyStocks />}
          {page === 'research' && <StockResearch initialSymbol={researchSymbol} />}
          {page === 'chat' && <AIChat />}
          {page === 'analytics' && <Analytics />}
          {page === 'watchlist' && <Watchlist onNavigate={navigate} />}
          {page === 'alerts' && <Alerts onAlertsChanged={loadUnread} />}
          {page === 'settings' && <Settings />}
        </main>
      </div>
    </div>
  );
}

import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Brain,
  CloudRain,
  Cpu,
  History,
  LayoutDashboard,
  LogIn,
  LogOut,
  Map as MapIcon,
  Menu,
  Moon,
  Settings,
  ShieldAlert,
  Sun,
  TrendingUp,
  Waves,
  X,
} from 'lucide-react';
import { clearAuthSession, getStoredUser } from '../services/api';

const NAV_ITEMS = [
  { path: '/', label: 'Command Dashboard', icon: LayoutDashboard },
  { path: '/map', label: 'India Flood Map', icon: MapIcon },
  { path: '/weather', label: 'Weather Analytics', icon: CloudRain },
  { path: '/rivers', label: 'River Monitoring', icon: Waves },
  { path: '/predictions', label: 'AI Predictions', icon: Brain },
  { path: '/projections', label: '10-Yr Outlook (2026-36)', icon: TrendingUp },
  { path: '/alerts', label: 'Alert Center', icon: AlertTriangle },
  { path: '/historical', label: 'Historical Floods', icon: History },
  { path: '/simulator', label: 'Sensor Simulator', icon: Cpu },
  { path: '/models', label: 'Model Performance', icon: BarChart3 },
  { path: '/admin', label: 'Admin Console', icon: ShieldAlert },
  { path: '/settings', label: 'System Settings', icon: Settings },
];

export default function DashboardLayout({ children, wsConnected, streamMode, darkMode, setDarkMode }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const user = getStoredUser();

  const handleLogout = () => {
    clearAuthSession();
    navigate('/login');
  };

  const bgClass = darkMode ? 'bg-slate-950 text-slate-100' : 'bg-slate-100 text-slate-900';
  const sidebarClass = darkMode ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200';
  const headerClass = darkMode ? 'bg-slate-900/90 border-slate-800' : 'bg-white/90 border-slate-200';

  return (
    <div className={`min-h-screen flex ${bgClass}`}>
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-30 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-40 w-64 border-r flex flex-col transition-transform duration-200 ${sidebarClass} ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-inherit">
          <Link to="/" className="flex items-center gap-2.5 font-bold text-lg tracking-tight">
            <div className="w-8 h-8 rounded-lg bg-sky-500 flex items-center justify-center text-white">
              <Waves className="w-5 h-5" />
            </div>
            <span>FloodGuard <span className="text-sky-400">AI</span></span>
          </Link>
          <button onClick={() => setSidebarOpen(false)} className="lg:hidden p-1">
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto p-3 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = location.pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
                onClick={() => setSidebarOpen(false)}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? 'bg-sky-500/15 text-sky-400 border border-sky-500/30'
                    : darkMode
                    ? 'text-slate-300 hover:bg-slate-800'
                    : 'text-slate-700 hover:bg-slate-100'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="p-3 border-t border-inherit text-xs space-y-2">
          <div className="px-2 py-1.5 rounded bg-amber-500/10 border border-amber-500/20 text-amber-400">
            Prototype Early Warning UI · Follow IMD, CWC & NDMA advisories.
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className={`h-16 px-4 lg:px-6 border-b backdrop-blur flex items-center justify-between sticky top-0 z-20 ${headerClass}`}>
          <div className="flex items-center gap-3">
            <button onClick={() => setSidebarOpen(true)} className="lg:hidden p-2 rounded-lg hover:bg-slate-800/40">
              <Menu className="w-5 h-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs font-medium">
              <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border ${
                wsConnected
                  ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
                  : 'bg-rose-500/10 text-rose-400 border-rose-500/30'
              }`}>
                <Activity className="w-3.5 h-3.5" />
                {streamMode === 'live-poll'
                  ? 'Live Open-Meteo Stream (15s)'
                  : wsConnected
                  ? 'WS Live Stream Active'
                  : 'WS Reconnecting...'}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => setDarkMode(!darkMode)}
              className="p-2 rounded-lg border border-slate-700/50 hover:bg-slate-800/30"
              title="Toggle theme"
            >
              {darkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-slate-700" />}
            </button>

            {user ? (
              <div className="flex items-center gap-2">
                <span className="hidden md:inline text-xs text-slate-400">
                  {user.full_name} ({user.role})
                </span>
                <button
                  onClick={handleLogout}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 text-slate-200 hover:bg-slate-700"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  Logout
                </button>
              </div>
            ) : (
              <Link
                to="/login"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-sky-600 text-white hover:bg-sky-500"
              >
                <LogIn className="w-3.5 h-3.5" />
                Sign In
              </Link>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 overflow-x-hidden">
          {children}
        </main>
      </div>
    </div>
  );
}

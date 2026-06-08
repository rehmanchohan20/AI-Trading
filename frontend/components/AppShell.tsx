"use client";

import {
  Activity,
  BarChart3,
  Bell,
  Brain,
  ClipboardList,
  FileDown,
  Gauge,
  History,
  KeyRound,
  LineChart,
  OctagonX,
  RefreshCcw,
  Settings,
  ShieldCheck,
  WalletCards
} from "lucide-react";
import type { ReactNode } from "react";
import type { ViewKey } from "../lib/platformData";
import { Disclaimer } from "./Disclaimer";

const navItems: Array<{ key: ViewKey; label: string; icon: ReactNode }> = [
  { key: "dashboard", label: "Dashboard", icon: <Gauge className="h-4 w-4" /> },
  { key: "scanner", label: "Scanner", icon: <Activity className="h-4 w-4" /> },
  { key: "portfolio", label: "Portfolio", icon: <WalletCards className="h-4 w-4" /> },
  { key: "history", label: "History", icon: <History className="h-4 w-4" /> },
  { key: "performance", label: "Performance", icon: <LineChart className="h-4 w-4" /> },
  { key: "insights", label: "AI Insights", icon: <Brain className="h-4 w-4" /> },
  { key: "backtesting", label: "Backtesting", icon: <BarChart3 className="h-4 w-4" /> },
  { key: "paper", label: "Paper", icon: <ClipboardList className="h-4 w-4" /> },
  { key: "settings", label: "Settings", icon: <Settings className="h-4 w-4" /> },
  { key: "tax", label: "Tax", icon: <FileDown className="h-4 w-4" /> },
  { key: "admin", label: "Admin", icon: <ShieldCheck className="h-4 w-4" /> }
];

export function AppShell({
  activeView,
  onViewChange,
  children
}: {
  activeView: ViewKey;
  onViewChange: (view: ViewKey) => void;
  children: ReactNode;
}) {
  return (
    <main className="min-h-screen bg-[#f4f7f9]">
      <Disclaimer />
      <header className="border-b border-line bg-white">
        <div className="flex flex-col gap-4 px-4 py-4 md:flex-row md:items-center md:justify-between md:px-6">
          <div>
            <h1 className="text-2xl font-semibold tracking-normal text-ink">AI Trading Platform</h1>
            <p className="mt-1 text-sm text-slate-600">Paper mode active. Live trading locked by phase gate.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button className="focus-ring inline-flex h-10 items-center gap-2 rounded-md border border-line bg-white px-3 text-sm font-semibold text-ink">
              <RefreshCcw className="h-4 w-4" aria-hidden="true" />
              Refresh
            </button>
            <button className="focus-ring inline-flex h-10 items-center gap-2 rounded-md border border-line bg-white px-3 text-sm font-semibold text-ink">
              <Bell className="h-4 w-4" aria-hidden="true" />
              Alerts
            </button>
            <button className="focus-ring inline-flex h-10 items-center gap-2 rounded-md border border-line bg-white px-3 text-sm font-semibold text-ink">
              <KeyRound className="h-4 w-4" aria-hidden="true" />
              Keys
            </button>
            <button className="focus-ring inline-flex h-10 items-center gap-2 rounded-md bg-danger px-3 text-sm font-semibold text-white">
              <OctagonX className="h-4 w-4" aria-hidden="true" />
              Kill
            </button>
          </div>
        </div>
        <nav className="overflow-x-auto border-t border-line px-4 md:px-6" aria-label="Platform views">
          <div className="flex min-w-max gap-1 py-2">
            {navItems.map((item) => {
              const active = item.key === activeView;
              return (
                <button
                  className={`focus-ring inline-flex h-9 items-center gap-2 rounded-md px-3 text-sm font-semibold ${
                    active ? "bg-ink text-white" : "text-slate-600 hover:bg-slate-100"
                  }`}
                  key={item.key}
                  onClick={() => onViewChange(item.key)}
                  type="button"
                >
                  {item.icon}
                  {item.label}
                </button>
              );
            })}
          </div>
        </nav>
      </header>
      {children}
    </main>
  );
}

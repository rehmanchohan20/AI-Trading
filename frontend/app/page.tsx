"use client";

import { AlertTriangle, Bell, KeyRound, OctagonX, RefreshCcw } from "lucide-react";
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Disclaimer } from "../components/Disclaimer";
import { RiskMeter } from "../components/RiskMeter";
import { SignalTable } from "../components/SignalTable";
import { equityCurve, positions, signals } from "../lib/mockData";

export default function DashboardPage() {
  return (
    <main className="min-h-screen bg-[#f4f7f9]">
      <Disclaimer />
      <header className="flex flex-col gap-4 border-b border-line bg-white px-4 py-4 md:flex-row md:items-center md:justify-between md:px-6">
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
          <button className="focus-ring inline-flex h-10 items-center gap-2 rounded-md bg-danger px-3 text-sm font-semibold text-white">
            <OctagonX className="h-4 w-4" aria-hidden="true" />
            Kill
          </button>
        </div>
      </header>

      <section className="grid gap-4 px-4 py-4 md:grid-cols-[1fr_320px] md:px-6">
        <div className="grid gap-4">
          <RiskMeter dailyDrawdown={0.018} exposure={0.124} qualityScore={89} />

          <div className="grid gap-4 lg:grid-cols-[1fr_360px]">
            <section className="rounded-md border border-line bg-white p-4">
              <div className="mb-3 flex items-center justify-between gap-3">
                <h2 className="text-base font-semibold text-ink">Equity Curve</h2>
                <span className="rounded-md bg-slate-100 px-2 py-1 text-xs font-semibold text-slate-600">Paper</span>
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={equityCurve} margin={{ top: 10, right: 12, bottom: 0, left: 0 }}>
                    <XAxis dataKey="day" tickLine={false} axisLine={false} />
                    <YAxis tickLine={false} axisLine={false} width={48} />
                    <Tooltip />
                    <Line type="monotone" dataKey="equity" stroke="#047C7A" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="rounded-md border border-line bg-white p-4">
              <h2 className="text-base font-semibold text-ink">Gate Status</h2>
              <div className="mt-4 space-y-3">
                <GateRow label="Phase 1 Sharpe" value="Pending OOS" status="Blocked" />
                <GateRow label="Paper parity" value="0/30 days" status="Blocked" />
                <GateRow label="Leakage audit" value="Not run" status="Blocked" />
                <GateRow label="Live trading" value="Locked" status="Blocked" />
              </div>
              <div className="mt-4 flex items-start gap-2 rounded-md border border-amber/40 bg-amber/10 p-3 text-sm text-ink">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber" aria-hidden="true" />
                <span>Accounts below USD 50 are unsupported for live mode due to exchange minimums and risk sizing.</span>
              </div>
            </section>
          </div>

          <section>
            <div className="mb-3 flex items-center justify-between gap-3">
              <h2 className="text-base font-semibold text-ink">Recent Signals</h2>
              <span className="text-sm text-slate-500">Minimum trade confidence: 65%</span>
            </div>
            <div className="overflow-x-auto">
              <SignalTable rows={signals} />
            </div>
          </section>
        </div>

        <aside className="grid content-start gap-4">
          <section className="rounded-md border border-line bg-white p-4">
            <h2 className="text-base font-semibold text-ink">Portfolio</h2>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <Stat label="Equity" value="$1,015.00" />
              <Stat label="Daily PnL" value="+$6.00" />
              <Stat label="Fees" value="$1.24" />
              <Stat label="Funding" value="$0.08" />
            </div>
          </section>

          <section className="rounded-md border border-line bg-white p-4">
            <h2 className="text-base font-semibold text-ink">Open Positions</h2>
            <div className="mt-3 space-y-3">
              {positions.map((position) => (
                <div className="rounded-md border border-line p-3" key={position.symbol}>
                  <div className="flex items-center justify-between gap-3">
                    <span className="font-semibold text-ink">{position.symbol}</span>
                    <span className="text-sm text-slate-600">{position.exposure}</span>
                  </div>
                  <div className="mt-2 flex items-center justify-between gap-3 text-sm">
                    <span className="text-slate-500">{position.risk}</span>
                    <span className="font-semibold text-teal">{position.pnl}</span>
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section className="rounded-md border border-line bg-white p-4">
            <h2 className="text-base font-semibold text-ink">Controls</h2>
            <div className="mt-4 grid gap-2">
              <button className="focus-ring inline-flex h-10 items-center justify-center gap-2 rounded-md border border-line bg-white px-3 text-sm font-semibold text-ink">
                <KeyRound className="h-4 w-4" aria-hidden="true" />
                API Keys
              </button>
              <button className="focus-ring h-10 rounded-md bg-ink px-3 text-sm font-semibold text-white">Paper Only</button>
            </div>
          </section>
        </aside>
      </section>
    </main>
  );
}

function GateRow({ label, value, status }: { label: string; value: string; status: string }) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-md border border-line px-3 py-2">
      <div>
        <div className="text-sm font-semibold text-ink">{label}</div>
        <div className="text-xs text-slate-500">{value}</div>
      </div>
      <span className="rounded-md bg-danger/10 px-2 py-1 text-xs font-semibold text-danger">{status}</span>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-line p-3">
      <div className="text-xs text-slate-500">{label}</div>
      <div className="mt-1 text-lg font-semibold text-ink">{value}</div>
    </div>
  );
}

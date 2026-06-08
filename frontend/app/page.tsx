"use client";

import { AlertTriangle, CircleDollarSign, LockKeyhole, ShieldAlert } from "lucide-react";
import { useState, type ReactNode } from "react";
import { AppShell } from "../components/AppShell";
import { EquityCurve } from "../components/EquityCurve";
import { RiskMeter } from "../components/RiskMeter";
import { SignalTable } from "../components/SignalTable";
import {
  alerts,
  costs,
  equityCurve,
  gateChecks,
  modelHealth,
  positions,
  signals,
  strategyMetrics,
  trades,
  type ViewKey
} from "../lib/platformData";

export default function DashboardPage() {
  const [activeView, setActiveView] = useState<ViewKey>("dashboard");

  return (
    <AppShell activeView={activeView} onViewChange={setActiveView}>
      <section className="min-w-0 px-4 py-4 md:px-6">{renderView(activeView)}</section>
    </AppShell>
  );
}

function renderView(view: ViewKey) {
  switch (view) {
    case "scanner":
      return <ScannerView />;
    case "portfolio":
      return <PortfolioView />;
    case "history":
      return <HistoryView />;
    case "performance":
      return <PerformanceView />;
    case "insights":
      return <InsightsView />;
    case "backtesting":
      return <BacktestingView />;
    case "paper":
      return <PaperView />;
    case "settings":
      return <SettingsView />;
    case "tax":
      return <TaxView />;
    case "admin":
      return <AdminView />;
    default:
      return <DashboardView />;
  }
}

function DashboardView() {
  return (
    <div className="grid min-w-0 gap-4">
      <RiskMeter dailyDrawdown={0.018} exposure={0.124} qualityScore={89} />
      <div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,1fr)_380px]">
        <Panel title="Equity Curve" action="Paper">
          <EquityCurve data={equityCurve} />
        </Panel>
        <Panel title="Phase Gate">
          <GateList compact />
          <MinimumAccountNotice />
        </Panel>
      </div>
      <div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,1fr)_380px]">
        <Panel title="Recent Signals">
          <SignalTable rows={signals.slice(0, 3)} />
        </Panel>
        <Panel title="Cost Controls">
          <KeyValueRows rows={costs} />
        </Panel>
      </div>
    </div>
  );
}

function ScannerView() {
  return (
    <Panel title="Market Scanner" action="65% minimum">
      <div className="overflow-x-auto">
        <SignalTable rows={signals} />
      </div>
    </Panel>
  );
}

function PortfolioView() {
  return (
    <div className="grid min-w-0 gap-4 lg:grid-cols-[minmax(0,1fr)_360px]">
      <Panel title="Positions">
        <Table
          columns={["Symbol", "Exposure", "PnL", "Beta", "Correlation", "Risk"]}
          rows={positions.map((position) => [
            position.symbol,
            pct(position.exposure),
            money(position.pnl),
            position.beta.toFixed(2),
            position.correlation.toFixed(2),
            position.risk
          ])}
        />
      </Panel>
      <Panel title="Exposure Rules">
        <KeyValueRows
          rows={[
            { label: "Max portfolio", value: "80%" },
            { label: "Max single asset", value: "30%" },
            { label: "BTC beta cap", value: "1.50" },
            { label: "Correlation cluster cap", value: "0.80" }
          ]}
        />
      </Panel>
    </div>
  );
}

function HistoryView() {
  return (
    <Panel title="Trade History">
      <Table
        columns={["Trade", "Symbol", "Side", "Entry", "Exit", "Net PnL", "Fees", "Funding", "Explanation"]}
        rows={trades.map((trade) => [
          trade.id,
          trade.symbol,
          trade.side,
          money(trade.entry),
          money(trade.exit),
          money(trade.pnl),
          money(trade.fees),
          money(trade.funding),
          trade.explanation
        ])}
      />
    </Panel>
  );
}

function PerformanceView() {
  return (
    <div className="grid min-w-0 gap-4">
      <Panel title="Strategy Performance">
        <Table
          columns={["Strategy", "Sharpe", "Sortino", "Max DD", "Win Rate", "Status"]}
          rows={strategyMetrics.map((strategy) => [
            strategy.name,
            strategy.sharpe.toFixed(2),
            strategy.sortino.toFixed(2),
            pct(strategy.drawdown),
            pct(strategy.winRate),
            strategy.status
          ])}
        />
      </Panel>
      <Panel title="Phase 1 Gate Evidence">
        <GateList />
      </Panel>
    </div>
  );
}

function InsightsView() {
  return (
    <div className="grid min-w-0 gap-4 lg:grid-cols-[minmax(0,1fr)_360px]">
      <Panel title="Model Health">
        <Table
          columns={["Model", "Accuracy", "Drift", "Status"]}
          rows={modelHealth.map((model) => [model.model, model.accuracy, model.drift, model.status])}
        />
      </Panel>
      <Panel title="Sentiment Gate">
        <StatusBlock
          icon={<LockKeyhole className="h-5 w-5" />}
          title="Sentiment disabled"
          text="Lead/lag and Granger validation must pass before sentiment affects live signals."
        />
      </Panel>
    </div>
  );
}

function BacktestingView() {
  return (
    <div className="grid min-w-0 gap-4 lg:grid-cols-[minmax(0,1fr)_360px]">
      <Panel title="Backtest Controls">
        <FormGrid
          rows={[
            ["Symbol", "BTC/USDT"],
            ["Window", "Walk-forward 180d train / 30d test"],
            ["Fees", "Taker 0.04% - 0.10% per leg"],
            ["Slippage", "Linear impact model"],
            ["Monte Carlo", "1000 randomized trade runs"]
          ]}
        />
      </Panel>
      <Panel title="Anti-Overfitting">
        <GateRow label="OOS holdout" value="20% untouched" status="Pass" />
        <GateRow label="Sharpe > 2.5 check" value="Not triggered" status="Pass" />
        <GateRow label="Permutation rank" value="Pending 500 shuffles" status="Blocked" />
      </Panel>
    </div>
  );
}

function PaperView() {
  return (
    <div className="grid min-w-0 gap-4 lg:grid-cols-[minmax(0,1fr)_360px]">
      <Panel title="Paper Trading">
        <KeyValueRows
          rows={[
            { label: "Paper equity", value: "$1,015.00" },
            { label: "Backtest parity", value: "12 / 30 days" },
            { label: "Latency simulation", value: "50ms - 300ms" },
            { label: "Partial fills", value: "Enabled" },
            { label: "Live toggle", value: "Locked" }
          ]}
        />
      </Panel>
      <Panel title="Parity Alerts">
        <AlertList />
      </Panel>
    </div>
  );
}

function SettingsView() {
  return (
    <div className="grid min-w-0 gap-4 lg:grid-cols-2">
      <Panel title="Risk Parameters">
        <FormGrid
          rows={[
            ["Risk per trade", "1.0% equity"],
            ["Daily drawdown halt", "5.0%"],
            ["Weekly drawdown halt", "10.0%"],
            ["Monthly drawdown halt", "20.0%"],
            ["Concurrent trades", "5 max"]
          ]}
        />
      </Panel>
      <Panel title="API Keys">
        <StatusBlock
          icon={<ShieldAlert className="h-5 w-5" />}
          title="Trade-only keys required"
          text="Withdrawal permissions are rejected, keys are encrypted, and plaintext is never logged."
        />
      </Panel>
    </div>
  );
}

function TaxView() {
  return (
    <Panel title="Tax Reports">
      <Table
        columns={["Year", "Method", "Realized PnL", "Fees", "Funding", "Export"]}
        rows={[
          ["2026", "FIFO", "$4.79", "$1.90", "$0.14", "CSV / PDF"],
          ["2025", "FIFO", "$0.00", "$0.00", "$0.00", "No trades"]
        ]}
      />
    </Panel>
  );
}

function AdminView() {
  return (
    <div className="grid min-w-0 gap-4 lg:grid-cols-[minmax(0,1fr)_360px]">
      <Panel title="System Health">
        <GateRow label="Data validation service" value="Healthy" status="Pass" />
        <GateRow label="Prediction service" value="Phase gated" status="Blocked" />
        <GateRow label="Exchange execution" value="Sandbox only" status="Blocked" />
        <GateRow label="Audit logger" value="Configured" status="Pass" />
      </Panel>
      <Panel title="Critical Controls">
        <button className="focus-ring inline-flex h-11 w-full items-center justify-center gap-2 rounded-md bg-danger px-3 text-sm font-semibold text-white">
          <AlertTriangle className="h-4 w-4" aria-hidden="true" />
          Halt All Strategies
        </button>
        <div className="mt-3">
          <MinimumAccountNotice />
        </div>
      </Panel>
    </div>
  );
}

function Panel({ title, action, children }: { title: string; action?: string; children: ReactNode }) {
  return (
    <section className="min-w-0 overflow-hidden rounded-md border border-line bg-white p-4">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2 className="text-base font-semibold text-ink">{title}</h2>
        {action ? <span className="rounded-md bg-slate-100 px-2 py-1 text-xs font-semibold text-slate-600">{action}</span> : null}
      </div>
      {children}
    </section>
  );
}

function GateList({ compact = false }: { compact?: boolean }) {
  const rows = compact ? gateChecks.slice(0, 4) : gateChecks;
  return (
    <div className="divide-y divide-line border-y border-line">
      {rows.map((check) => (
        <GateRow key={check.label} label={check.label} value={check.value} status={check.status} />
      ))}
    </div>
  );
}

function GateRow({ label, value, status }: { label: string; value: string; status: string }) {
  const pass = status === "Pass";
  return (
    <div className="flex items-center justify-between gap-3 py-3">
      <div>
        <div className="text-sm font-semibold text-ink">{label}</div>
        <div className="text-xs text-slate-500">{value}</div>
      </div>
      <span className={`rounded-md px-2 py-1 text-xs font-semibold ${pass ? "bg-teal/10 text-teal" : "bg-danger/10 text-danger"}`}>
        {status}
      </span>
    </div>
  );
}

function KeyValueRows({ rows }: { rows: Array<{ label: string; value: string }> }) {
  return (
    <div className="divide-y divide-line border-y border-line">
      {rows.map((row) => (
        <div className="flex items-center justify-between gap-3 py-3" key={row.label}>
          <span className="text-sm text-slate-600">{row.label}</span>
          <span className="text-sm font-semibold text-ink">{row.value}</span>
        </div>
      ))}
    </div>
  );
}

function Table({ columns, rows }: { columns: string[]; rows: string[][] }) {
  return (
    <div className="w-full max-w-full overflow-x-auto">
      <table className="w-full min-w-[720px] border-collapse text-left text-sm">
        <thead className="border-b border-line bg-slate-50 text-xs uppercase text-slate-500">
          <tr>
            {columns.map((column) => (
              <th className="px-4 py-3 font-semibold" key={column}>
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr className="border-b border-line last:border-0" key={rowIndex}>
              {row.map((cell, cellIndex) => (
                <td className={`px-4 py-3 ${cellIndex === 0 ? "font-semibold text-ink" : "text-slate-600"}`} key={`${rowIndex}-${cellIndex}`}>
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function FormGrid({ rows }: { rows: string[][] }) {
  return (
    <div className="grid gap-3 md:grid-cols-2">
      {rows.map(([label, value]) => (
        <label className="grid gap-1" key={label}>
          <span className="text-xs font-semibold uppercase text-slate-500">{label}</span>
          <input className="focus-ring h-10 rounded-md border border-line bg-white px-3 text-sm text-ink" readOnly value={value} />
        </label>
      ))}
    </div>
  );
}

function AlertList() {
  return (
    <div className="divide-y divide-line border-y border-line">
      {alerts.map((alert) => (
        <div className="py-3" key={alert.label}>
          <div className="flex items-center justify-between gap-3">
            <span className="text-sm font-semibold text-ink">{alert.label}</span>
            <span className="text-xs font-semibold text-amber">{alert.priority}</span>
          </div>
          <div className="mt-1 text-sm text-slate-500">{alert.target}</div>
        </div>
      ))}
    </div>
  );
}

function StatusBlock({ icon, title, text }: { icon: ReactNode; title: string; text: string }) {
  return (
    <div className="flex items-start gap-3 rounded-md border border-line bg-slate-50 p-4">
      <div className="mt-0.5 text-amber">{icon}</div>
      <div>
        <div className="text-sm font-semibold text-ink">{title}</div>
        <p className="mt-1 text-sm text-slate-600">{text}</p>
      </div>
    </div>
  );
}

function MinimumAccountNotice() {
  return (
    <div className="mt-4 flex items-start gap-2 rounded-md border border-amber/40 bg-amber/10 p-3 text-sm text-ink">
      <CircleDollarSign className="mt-0.5 h-4 w-4 shrink-0 text-amber" aria-hidden="true" />
      <span>Accounts below USD 50 are unsupported for live mode due to exchange minimums and risk sizing.</span>
    </div>
  );
}

function money(value: number) {
  const prefix = value < 0 ? "-" : "";
  return `${prefix}$${Math.abs(value).toLocaleString(undefined, { maximumFractionDigits: 2, minimumFractionDigits: 2 })}`;
}

function pct(value: number) {
  return `${(value * 100).toFixed(1)}%`;
}

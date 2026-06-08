type RiskMeterProps = {
  dailyDrawdown: number;
  exposure: number;
  qualityScore: number;
};

export function RiskMeter({ dailyDrawdown, exposure, qualityScore }: RiskMeterProps) {
  const drawdownPct = Math.round(dailyDrawdown * 1000) / 10;
  const exposurePct = Math.round(exposure * 1000) / 10;

  return (
    <div className="grid gap-3 md:grid-cols-3">
      <MetricBar label="Daily drawdown" value={`${drawdownPct}%`} pct={Math.min(dailyDrawdown / 0.05, 1)} tone="danger" />
      <MetricBar label="Portfolio exposure" value={`${exposurePct}%`} pct={Math.min(exposure / 0.8, 1)} tone="teal" />
      <MetricBar label="Data quality" value={`${qualityScore}/100`} pct={qualityScore / 100} tone="amber" reverse />
    </div>
  );
}

function MetricBar({
  label,
  value,
  pct,
  tone,
  reverse = false
}: {
  label: string;
  value: string;
  pct: number;
  tone: "danger" | "teal" | "amber";
  reverse?: boolean;
}) {
  const color = tone === "danger" ? "bg-danger" : tone === "teal" ? "bg-teal" : "bg-amber";
  const width = `${Math.max(4, Math.min(100, pct * 100))}%`;
  const status = reverse ? (pct < 0.7 ? "Suppressed" : "Healthy") : pct >= 1 ? "Limit" : "Within limit";

  return (
    <div className="rounded-md border border-line bg-white p-4">
      <div className="flex items-center justify-between gap-3">
        <span className="text-sm text-slate-600">{label}</span>
        <span className="text-sm font-semibold text-ink">{value}</span>
      </div>
      <div className="mt-3 h-2 rounded bg-slate-100">
        <div className={`h-2 rounded ${color}`} style={{ width }} />
      </div>
      <div className="mt-2 text-xs text-slate-500">{status}</div>
    </div>
  );
}

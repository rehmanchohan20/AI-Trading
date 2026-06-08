import { CirclePause, TrendingUp } from "lucide-react";

type Signal = {
  symbol: string;
  action: string;
  confidence: number;
  quality: number;
  horizon: string;
  regime: string;
  reason: string;
};

export function SignalTable({ rows }: { rows: Signal[] }) {
  return (
    <div className="w-full max-w-full overflow-x-auto rounded-md border border-line bg-white">
      <table className="w-full min-w-[720px] border-collapse text-left text-sm">
        <thead className="border-b border-line bg-slate-50 text-xs uppercase text-slate-500">
          <tr>
            <th className="px-4 py-3 font-semibold">Symbol</th>
            <th className="px-4 py-3 font-semibold">Action</th>
            <th className="px-4 py-3 font-semibold">Confidence</th>
            <th className="px-4 py-3 font-semibold">Quality</th>
            <th className="px-4 py-3 font-semibold">Horizon</th>
            <th className="px-4 py-3 font-semibold">Regime</th>
            <th className="px-4 py-3 font-semibold">Reason</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr className="border-b border-line last:border-0" key={row.symbol}>
              <td className="px-4 py-3 font-semibold text-ink">{row.symbol}</td>
              <td className="px-4 py-3">
                <span className="inline-flex items-center gap-2 rounded-md border border-line px-2 py-1">
                  {row.action === "BUY" ? (
                    <TrendingUp className="h-4 w-4 text-teal" aria-hidden="true" />
                  ) : (
                    <CirclePause className="h-4 w-4 text-amber" aria-hidden="true" />
                  )}
                  {row.action}
                </span>
              </td>
              <td className="px-4 py-3">{row.confidence}%</td>
              <td className="px-4 py-3">{row.quality}/100</td>
              <td className="px-4 py-3">{row.horizon}</td>
              <td className="px-4 py-3">{row.regime}</td>
              <td className="px-4 py-3 text-slate-600">{row.reason}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

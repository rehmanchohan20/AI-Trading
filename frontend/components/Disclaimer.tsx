import { ShieldAlert } from "lucide-react";

export function Disclaimer() {
  return (
    <section className="flex items-start gap-3 border-b border-line bg-white px-4 py-3 text-sm text-ink md:px-6">
      <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber" aria-hidden="true" />
      <p className="max-w-5xl">
        This platform does not provide financial advice. All trading involves risk. Past performance is not indicative of
        future results. Live trading is locked until phase gates, paper parity, exchange ToS review, and legal review pass.
      </p>
    </section>
  );
}

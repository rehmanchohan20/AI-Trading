from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class ReconciliationIssue:
    symbol: str
    field: str
    internal_value: float
    exchange_value: float
    difference: float


@dataclass(frozen=True)
class ReconciliationReport:
    matched: bool
    issues: tuple[ReconciliationIssue, ...]
    should_halt_new_trades: bool


class PositionReconciler:
    def __init__(self, *, quantity_tolerance: float = 1e-8, pnl_tolerance_usd: float = 0.10, pnl_tolerance_pct: float = 0.001) -> None:
        self.quantity_tolerance = quantity_tolerance
        self.pnl_tolerance_usd = pnl_tolerance_usd
        self.pnl_tolerance_pct = pnl_tolerance_pct

    def reconcile_positions(
        self,
        *,
        internal_quantities: Mapping[str, float],
        exchange_quantities: Mapping[str, float],
    ) -> ReconciliationReport:
        issues: list[ReconciliationIssue] = []
        symbols = set(internal_quantities) | set(exchange_quantities)
        for symbol in sorted(symbols):
            internal = internal_quantities.get(symbol, 0.0)
            exchange = exchange_quantities.get(symbol, 0.0)
            difference = exchange - internal
            if abs(difference) > self.quantity_tolerance:
                issues.append(ReconciliationIssue(symbol, "quantity", internal, exchange, difference))
        return ReconciliationReport(
            matched=not issues,
            issues=tuple(issues),
            should_halt_new_trades=bool(issues),
        )

    def reconcile_realized_pnl(self, *, internal_pnl: float, exchange_pnl: float) -> ReconciliationReport:
        difference = exchange_pnl - internal_pnl
        pct_gap = abs(difference) / abs(exchange_pnl) if exchange_pnl else (0.0 if difference == 0 else 1.0)
        breach = abs(difference) > self.pnl_tolerance_usd or pct_gap > self.pnl_tolerance_pct
        issues = (
            ReconciliationIssue("PORTFOLIO", "realized_pnl", internal_pnl, exchange_pnl, difference),
        ) if breach else ()
        return ReconciliationReport(
            matched=not breach,
            issues=issues,
            should_halt_new_trades=breach,
        )

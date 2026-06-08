from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from trading_core.models import FeeSchedule, Trade


@dataclass(frozen=True)
class FeeDragAnalysis:
    round_trip_fee_rate: float
    minimum_required_move: float
    annual_fee_drag: float
    break_even_win_rate: float
    funding_cost: float
    gross_pnl: float
    net_pnl: float
    fee_drag_ratio: float
    viable: bool
    rejection_reason: str | None = None


class FeeDragAnalyzer:
    def __init__(self, fee_schedule: FeeSchedule | None = None) -> None:
        self.fee_schedule = fee_schedule or FeeSchedule()

    def analyze(
        self,
        trades: Sequence[Trade],
        *,
        average_reward_risk: float,
        trades_per_year: int,
        use_taker: bool = True,
    ) -> FeeDragAnalysis:
        round_trip_fee_rate = self.fee_schedule.round_trip_fee_rate(use_taker=use_taker)
        minimum_required_move = round_trip_fee_rate
        gross_pnl = sum(trade.gross_pnl for trade in trades)
        fees = sum(trade.fees for trade in trades)
        funding = sum(trade.funding_cost for trade in trades)
        net_pnl = sum(trade.net_pnl for trade in trades)
        average_notional = self._average_notional(trades)
        annual_fee_drag = average_notional * round_trip_fee_rate * trades_per_year
        break_even_win_rate = self.break_even_win_rate(average_reward_risk, round_trip_fee_rate)
        fee_drag_ratio = 1.0 if gross_pnl <= 0 else fees / gross_pnl

        viable = fee_drag_ratio <= 0.30 and net_pnl > 0
        rejection_reason = None
        if fee_drag_ratio > 0.30:
            rejection_reason = "fee_drag_exceeds_30_percent_of_gross_pnl"
        elif net_pnl <= 0:
            rejection_reason = "fee_adjusted_net_pnl_not_positive"

        return FeeDragAnalysis(
            round_trip_fee_rate=round_trip_fee_rate,
            minimum_required_move=minimum_required_move,
            annual_fee_drag=annual_fee_drag,
            break_even_win_rate=break_even_win_rate,
            funding_cost=funding,
            gross_pnl=gross_pnl,
            net_pnl=net_pnl,
            fee_drag_ratio=fee_drag_ratio,
            viable=viable,
            rejection_reason=rejection_reason,
        )

    def break_even_win_rate(self, reward_risk_ratio: float, fee_rate: float) -> float:
        if reward_risk_ratio <= 0:
            return 1.0
        # Base break-even for R:R, nudged upward by round-trip fees.
        return min(1.0, (1.0 / (1.0 + reward_risk_ratio)) + fee_rate)

    def _average_notional(self, trades: Sequence[Trade]) -> float:
        if not trades:
            return 0.0
        return sum(abs(trade.entry_price * trade.quantity) for trade in trades) / len(trades)

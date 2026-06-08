from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Sequence

from trading_core.models import BacktestMetrics, Candle, FeeSchedule, Trade, TradeSide

from .metrics import compute_metrics, max_drawdown

SignalFunction = Callable[[Sequence[Candle], int], int]


@dataclass(frozen=True)
class BacktestResult:
    trades: tuple[Trade, ...]
    equity_curve: tuple[float, ...]
    metrics: BacktestMetrics
    rejected: bool
    rejection_reasons: tuple[str, ...]


class BacktestEngine:
    def __init__(
        self,
        *,
        starting_equity: float = 1_000.0,
        fee_schedule: FeeSchedule | None = None,
        slippage_multiplier: float = 0.5,
    ) -> None:
        self.starting_equity = starting_equity
        self.fee_schedule = fee_schedule or FeeSchedule()
        self.slippage_multiplier = slippage_multiplier

    def run_long_flat(
        self,
        candles: Sequence[Candle],
        signal_fn: SignalFunction,
        *,
        risk_fraction: float = 0.01,
    ) -> BacktestResult:
        if len(candles) < 2:
            raise ValueError("at least two candles are required")

        cash = self.starting_equity
        equity_curve: list[float] = [cash]
        open_entry: tuple[float, float, datetime, float] | None = None
        trades: list[Trade] = []

        for index, candle in enumerate(candles):
            signal = signal_fn(candles, index)
            close = candle.close

            if open_entry:
                entry_price, quantity, entry_time, entry_fee = open_entry
                mark_to_market = cash + quantity * close
                equity_curve.append(mark_to_market)
                if signal <= 0:
                    exit_price = self.apply_slippage(close, quantity, candle.volume, candle.high - candle.low, side="SELL")
                    exit_value = quantity * exit_price
                    exit_fee = exit_value * self.fee_schedule.taker_fee_rate
                    cash += exit_value - exit_fee
                    trades.append(
                        Trade(
                            symbol=candle.symbol,
                            side=TradeSide.BUY,
                            entry_price=entry_price,
                            exit_price=exit_price,
                            quantity=quantity,
                            entry_time=entry_time,
                            exit_time=candle.timestamp,
                            fees=entry_fee + exit_fee,
                            funding_cost=0.0,
                        )
                    )
                    open_entry = None
                continue

            equity_curve.append(cash)
            if signal > 0:
                notional = cash * risk_fraction
                entry_price = self.apply_slippage(close, notional / close, candle.volume, candle.high - candle.low, side="BUY")
                quantity = notional / entry_price
                entry_fee = notional * self.fee_schedule.taker_fee_rate
                if notional + entry_fee <= cash:
                    cash -= notional + entry_fee
                    open_entry = (entry_price, quantity, candle.timestamp, entry_fee)

        if open_entry:
            entry_price, quantity, entry_time, entry_fee = open_entry
            final = candles[-1]
            exit_price = self.apply_slippage(final.close, quantity, final.volume, final.high - final.low, side="SELL")
            exit_value = quantity * exit_price
            exit_fee = exit_value * self.fee_schedule.taker_fee_rate
            cash += exit_value - exit_fee
            trades.append(
                Trade(
                    symbol=final.symbol,
                    side=TradeSide.BUY,
                    entry_price=entry_price,
                    exit_price=exit_price,
                    quantity=quantity,
                    entry_time=entry_time,
                    exit_time=final.timestamp,
                    fees=entry_fee + exit_fee,
                )
            )
            equity_curve.append(cash)

        metrics = compute_metrics(
            trades=trades,
            equity_curve=equity_curve,
            periods_per_year=self._periods_per_year(candles),
            starting_equity=self.starting_equity,
            average_rr=self._average_reward_risk(trades),
        )
        rejection_reasons = self._viability_rejections(metrics)
        return BacktestResult(
            trades=tuple(trades),
            equity_curve=tuple(equity_curve),
            metrics=metrics,
            rejected=bool(rejection_reasons),
            rejection_reasons=tuple(rejection_reasons),
        )

    def apply_slippage(self, price: float, quantity: float, average_volume: float, volatility_proxy: float, *, side: str) -> float:
        if average_volume <= 0:
            impact = 0.001
        else:
            impact = (quantity / average_volume) * max(volatility_proxy / price, 0.0) * self.slippage_multiplier
        if side.upper() == "BUY":
            return price * (1.0 + impact)
        return price * (1.0 - impact)

    def monte_carlo_trade_ordering(self, trades: Sequence[Trade], *, runs: int = 1000) -> tuple[float, ...]:
        pnl_values = [trade.net_pnl for trade in trades]
        if not pnl_values:
            return tuple()
        drawdowns: list[float] = []
        for _ in range(runs):
            shuffled = pnl_values[:]
            random.shuffle(shuffled)
            equity = self.starting_equity
            curve = [equity]
            for pnl in shuffled:
                equity += pnl
                curve.append(equity)
            drawdowns.append(max_drawdown(curve))
        return tuple(drawdowns)

    def permutation_test_rank(
        self,
        real_net_pnl: float,
        returns: Sequence[float],
        *,
        runs: int = 500,
    ) -> float:
        if not returns:
            return 1.0
        simulated = []
        for _ in range(runs):
            shuffled = list(returns)
            random.shuffle(shuffled)
            simulated.append(sum(shuffled))
        better_or_equal = sum(1 for value in simulated if value >= real_net_pnl)
        return better_or_equal / runs

    def _viability_rejections(self, metrics: BacktestMetrics) -> list[str]:
        failures: list[str] = []
        if metrics.sharpe <= 1.0:
            failures.append("sharpe_not_above_1_0")
        if metrics.sortino <= 1.5:
            failures.append("sortino_not_above_1_5")
        if metrics.calmar <= 1.0:
            failures.append("calmar_not_above_1_0")
        if metrics.max_drawdown >= 0.15:
            failures.append("max_drawdown_not_below_15_percent")
        if metrics.win_rate <= 0.52:
            failures.append("win_rate_not_above_52_percent")
        if metrics.profit_factor <= 1.4:
            failures.append("profit_factor_not_above_1_4")
        if metrics.fee_adjusted_net_pnl <= 0:
            failures.append("fee_adjusted_net_pnl_not_positive")
        if metrics.fee_drag_ratio > 0.30:
            failures.append("fee_drag_exceeds_30_percent")
        if metrics.sharpe > 2.5:
            failures.append("sharpe_above_2_5_requires_overfitting_investigation")
        return failures

    def _periods_per_year(self, candles: Sequence[Candle]) -> int:
        if len(candles) < 2:
            return 365
        delta = candles[1].timestamp - candles[0].timestamp
        seconds = max(delta.total_seconds(), 1.0)
        return int(365 * 24 * 60 * 60 / seconds)

    def _average_reward_risk(self, trades: Sequence[Trade]) -> float:
        wins = [trade.net_pnl for trade in trades if trade.net_pnl > 0]
        losses = [abs(trade.net_pnl) for trade in trades if trade.net_pnl < 0]
        if not wins or not losses:
            return 0.0
        return (sum(wins) / len(wins)) / (sum(losses) / len(losses))

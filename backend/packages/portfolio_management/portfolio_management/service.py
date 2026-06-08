from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from statistics import mean, pstdev
from typing import Sequence

from trading_core.models import Position, Trade


@dataclass(frozen=True)
class PortfolioMetrics:
    equity: float
    realized_pnl: float
    unrealized_pnl: float
    win_rate: float
    profit_factor: float
    sharpe_rolling: float
    sortino_rolling: float
    calmar: float
    max_drawdown: float
    average_holding_seconds: float
    fees: float
    funding_cost: float


@dataclass(frozen=True)
class PortfolioSnapshot:
    cash: float
    positions: tuple[Position, ...]
    trades: tuple[Trade, ...]
    equity_curve: tuple[float, ...]


class PortfolioService:
    def snapshot(
        self,
        *,
        cash: float,
        positions: Sequence[Position],
        trades: Sequence[Trade],
        equity_curve: Sequence[float],
    ) -> PortfolioSnapshot:
        return PortfolioSnapshot(
            cash=cash,
            positions=tuple(positions),
            trades=tuple(trades),
            equity_curve=tuple(equity_curve),
        )

    def metrics(self, snapshot: PortfolioSnapshot, *, periods_per_year: int = 365) -> PortfolioMetrics:
        position_value = sum(position.current_price * position.quantity for position in snapshot.positions)
        unrealized = sum(position.unrealized_pnl for position in snapshot.positions)
        realized = sum(trade.net_pnl for trade in snapshot.trades)
        equity = snapshot.cash + position_value

        wins = [trade.net_pnl for trade in snapshot.trades if trade.net_pnl > 0]
        losses = [abs(trade.net_pnl) for trade in snapshot.trades if trade.net_pnl < 0]
        win_rate = len(wins) / len(snapshot.trades) if snapshot.trades else 0.0
        profit_factor = sum(wins) / sum(losses) if losses else (999.0 if wins else 0.0)

        returns = _returns(snapshot.equity_curve)
        sharpe = _sharpe(returns, periods_per_year)
        sortino = _sortino(returns, periods_per_year)
        drawdown = _max_drawdown(snapshot.equity_curve)
        cagr = _cagr(snapshot.equity_curve, periods_per_year)
        calmar = cagr / drawdown if drawdown > 0 else 0.0
        average_holding_seconds = self._average_holding_seconds(snapshot.trades)

        return PortfolioMetrics(
            equity=equity,
            realized_pnl=realized,
            unrealized_pnl=unrealized,
            win_rate=win_rate,
            profit_factor=profit_factor,
            sharpe_rolling=sharpe,
            sortino_rolling=sortino,
            calmar=calmar,
            max_drawdown=drawdown,
            average_holding_seconds=average_holding_seconds,
            fees=sum(trade.fees for trade in snapshot.trades),
            funding_cost=sum(trade.funding_cost for trade in snapshot.trades),
        )

    def _average_holding_seconds(self, trades: Sequence[Trade]) -> float:
        if not trades:
            return 0.0
        durations = [(trade.exit_time - trade.entry_time).total_seconds() for trade in trades]
        return mean(durations)


def _returns(equity_curve: Sequence[float]) -> list[float]:
    return [
        (current - previous) / previous
        for previous, current in zip(equity_curve, equity_curve[1:])
        if previous > 0
    ]


def _sharpe(returns: Sequence[float], periods_per_year: int) -> float:
    if len(returns) < 2:
        return 0.0
    volatility = pstdev(returns)
    if volatility == 0:
        return 0.0
    return (mean(returns) / volatility) * sqrt(periods_per_year)


def _sortino(returns: Sequence[float], periods_per_year: int) -> float:
    downside = [value for value in returns if value < 0]
    if len(downside) < 2:
        return 0.0
    downside_dev = pstdev(downside)
    if downside_dev == 0:
        return 0.0
    return (mean(returns) / downside_dev) * sqrt(periods_per_year)


def _max_drawdown(equity_curve: Sequence[float]) -> float:
    if not equity_curve:
        return 0.0
    peak = equity_curve[0]
    worst = 0.0
    for equity in equity_curve:
        peak = max(peak, equity)
        if peak > 0:
            worst = max(worst, (peak - equity) / peak)
    return worst


def _cagr(equity_curve: Sequence[float], periods_per_year: int) -> float:
    if len(equity_curve) < 2 or equity_curve[0] <= 0 or equity_curve[-1] <= 0:
        return 0.0
    years = max(len(equity_curve) / periods_per_year, 1 / periods_per_year)
    return (equity_curve[-1] / equity_curve[0]) ** (1 / years) - 1

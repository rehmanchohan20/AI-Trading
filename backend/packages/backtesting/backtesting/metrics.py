from __future__ import annotations

from math import sqrt
from statistics import mean, pstdev
from typing import Sequence

from trading_core.models import BacktestMetrics, Trade


def max_drawdown(equity_curve: Sequence[float]) -> float:
    if not equity_curve:
        return 0.0
    peak = equity_curve[0]
    worst = 0.0
    for equity in equity_curve:
        peak = max(peak, equity)
        if peak > 0:
            worst = max(worst, (peak - equity) / peak)
    return worst


def compute_metrics(
    *,
    trades: Sequence[Trade],
    equity_curve: Sequence[float],
    periods_per_year: int = 365,
    starting_equity: float,
    average_rr: float = 0.0,
) -> BacktestMetrics:
    if not equity_curve or starting_equity <= 0:
        return BacktestMetrics()

    returns = [
        (current - previous) / previous
        for previous, current in zip(equity_curve, equity_curve[1:])
        if previous > 0
    ]
    ending_equity = equity_curve[-1]
    years = max(len(equity_curve) / periods_per_year, 1 / periods_per_year)
    cagr = (ending_equity / starting_equity) ** (1 / years) - 1 if ending_equity > 0 else -1.0

    sharpe = _sharpe(returns, periods_per_year)
    sortino = _sortino(returns, periods_per_year)
    drawdown = max_drawdown(equity_curve)
    calmar = cagr / drawdown if drawdown > 0 else 0.0

    wins = [trade.net_pnl for trade in trades if trade.net_pnl > 0]
    losses = [abs(trade.net_pnl) for trade in trades if trade.net_pnl < 0]
    win_rate = len(wins) / len(trades) if trades else 0.0
    profit_factor = sum(wins) / sum(losses) if losses else (999.0 if wins else 0.0)
    gross_pnl = sum(trade.gross_pnl for trade in trades)
    fees = sum(trade.fees for trade in trades)
    fee_drag_ratio = 1.0 if gross_pnl <= 0 and fees > 0 else (fees / gross_pnl if gross_pnl > 0 else 0.0)

    return BacktestMetrics(
        cagr=cagr,
        sharpe=sharpe,
        sortino=sortino,
        calmar=calmar,
        max_drawdown=drawdown,
        win_rate=win_rate,
        profit_factor=profit_factor,
        average_rr=average_rr,
        fee_adjusted_net_pnl=sum(trade.net_pnl for trade in trades),
        fee_drag_ratio=fee_drag_ratio,
        trade_count=len(trades),
    )


def _sharpe(returns: Sequence[float], periods_per_year: int) -> float:
    if len(returns) < 2:
        return 0.0
    volatility = pstdev(returns)
    if volatility == 0:
        return 0.0
    return (mean(returns) / volatility) * sqrt(periods_per_year)


def _sortino(returns: Sequence[float], periods_per_year: int) -> float:
    if len(returns) < 2:
        return 0.0
    downside = [value for value in returns if value < 0]
    if not downside:
        return 999.0
    downside_dev = pstdev(downside)
    if downside_dev == 0:
        return 0.0
    return (mean(returns) / downside_dev) * sqrt(periods_per_year)

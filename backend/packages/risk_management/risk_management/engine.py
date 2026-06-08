from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

from trading_core.models import FeeSchedule, OrderIntent, Position, RiskDecision, RiskLimits

from .correlation import beta_to_benchmark, correlation_matrix


@dataclass(frozen=True)
class AccountState:
    equity: float
    daily_drawdown: float
    weekly_drawdown: float
    monthly_drawdown: float
    open_trade_count: int
    total_notional_exposure: float


class RiskManagementEngine:
    def __init__(self, limits: RiskLimits | None = None, fee_schedule: FeeSchedule | None = None) -> None:
        self.limits = limits or RiskLimits()
        self.fee_schedule = fee_schedule or FeeSchedule()

    def half_kelly_fraction(self, *, win_probability: float, reward_risk_ratio: float) -> float:
        if reward_risk_ratio <= 0:
            return 0.0
        raw_kelly = win_probability - ((1.0 - win_probability) / reward_risk_ratio)
        half_kelly = max(0.0, raw_kelly / 2.0)
        return min(half_kelly, 0.05)

    def volatility_position_size(
        self,
        *,
        account_equity: float,
        atr: float,
        atr_multiplier: float,
        risk_per_trade: float | None = None,
    ) -> float:
        if account_equity <= 0 or atr <= 0 or atr_multiplier <= 0:
            return 0.0
        risk = risk_per_trade if risk_per_trade is not None else self.limits.max_risk_per_trade
        dollars_at_risk = account_equity * min(risk, self.limits.max_risk_per_trade)
        return dollars_at_risk / (atr * atr_multiplier)

    def atr_stop_loss(self, *, entry_price: float, side: str, atr: float, multiplier: float = 1.5) -> float:
        if side.upper() == "BUY":
            return entry_price - atr * multiplier
        if side.upper() == "SELL":
            return entry_price + atr * multiplier
        raise ValueError("side must be BUY or SELL")

    def trailing_stop_active(self, *, entry_price: float, current_price: float, side: str) -> bool:
        if entry_price <= 0:
            return False
        if side.upper() == "BUY":
            return (current_price - entry_price) / entry_price >= 0.015
        if side.upper() == "SELL":
            return (entry_price - current_price) / entry_price >= 0.015
        raise ValueError("side must be BUY or SELL")

    def validate_order(
        self,
        intent: OrderIntent,
        *,
        account: AccountState,
        open_positions: Sequence[Position],
        returns_by_symbol: Mapping[str, Sequence[float]] | None = None,
        btc_returns: Sequence[float] | None = None,
        candidate_returns: Sequence[float] | None = None,
        funding_cost_per_day: float = 0.0,
    ) -> RiskDecision:
        reasons: list[str] = []
        adjusted_quantity = intent.quantity

        if account.equity < self.limits.min_live_account_usd:
            reasons.append("account_below_minimum_viable_live_threshold")
        if account.daily_drawdown >= self.limits.max_daily_drawdown:
            reasons.append("daily_drawdown_circuit_breaker")
        elif account.daily_drawdown >= self.limits.warning_daily_drawdown:
            adjusted_quantity *= 0.5
            reasons.append("daily_drawdown_warning_reduce_size_50_percent")
        if account.weekly_drawdown >= self.limits.max_weekly_drawdown:
            reasons.append("weekly_drawdown_limit")
        if account.monthly_drawdown >= self.limits.max_monthly_drawdown:
            reasons.append("monthly_drawdown_limit")
        if account.open_trade_count >= self.limits.max_open_trades:
            reasons.append("max_concurrent_open_trades")

        new_notional = abs(adjusted_quantity * intent.estimated_price)
        if account.equity > 0:
            projected_exposure = (account.total_notional_exposure + new_notional) / account.equity
            if projected_exposure > self.limits.max_portfolio_exposure:
                scale = max(0.0, (self.limits.max_portfolio_exposure * account.equity - account.total_notional_exposure) / new_notional)
                adjusted_quantity *= min(1.0, scale)
                reasons.append("portfolio_exposure_reduced")

            single_asset_exposure = self._projected_symbol_exposure(intent.symbol, open_positions, new_notional) / account.equity
            if single_asset_exposure > self.limits.max_single_asset_exposure:
                reasons.append("single_asset_exposure_limit")

        if funding_cost_per_day > self.limits.max_funding_cost_per_day:
            reasons.append("funding_cost_limit")

        if returns_by_symbol and candidate_returns:
            adjusted_quantity, correlation_reason = self._apply_correlation_adjustment(
                intent,
                adjusted_quantity,
                open_positions,
                returns_by_symbol,
                candidate_returns,
            )
            if correlation_reason:
                reasons.append(correlation_reason)

        if btc_returns and candidate_returns:
            beta = beta_to_benchmark(candidate_returns, btc_returns)
            if abs(beta) > self.limits.max_portfolio_beta_to_btc:
                reasons.append("portfolio_beta_to_btc_limit")

        estimated_fee = abs(adjusted_quantity * intent.estimated_price) * self.fee_schedule.round_trip_fee_rate()
        required_move = self.fee_schedule.round_trip_fee_rate()

        hard_failures = {
            "account_below_minimum_viable_live_threshold",
            "daily_drawdown_circuit_breaker",
            "weekly_drawdown_limit",
            "monthly_drawdown_limit",
            "max_concurrent_open_trades",
            "single_asset_exposure_limit",
            "funding_cost_limit",
            "portfolio_beta_to_btc_limit",
        }
        approved = adjusted_quantity > 0 and not any(reason in hard_failures for reason in reasons)
        return RiskDecision(
            approved=approved,
            adjusted_quantity=adjusted_quantity if approved else 0.0,
            reasons=tuple(reasons),
            estimated_fee=estimated_fee if approved else 0.0,
            required_move_to_profit=required_move,
        )

    def _projected_symbol_exposure(self, symbol: str, open_positions: Sequence[Position], new_notional: float) -> float:
        existing = sum(position.notional for position in open_positions if position.symbol == symbol)
        return existing + new_notional

    def _apply_correlation_adjustment(
        self,
        intent: OrderIntent,
        quantity: float,
        open_positions: Sequence[Position],
        returns_by_symbol: Mapping[str, Sequence[float]],
        candidate_returns: Sequence[float],
    ) -> tuple[float, str | None]:
        if not open_positions:
            return quantity, None

        extended = dict(returns_by_symbol)
        extended[intent.symbol] = candidate_returns
        matrix = correlation_matrix(extended)
        cluster_symbols = {
            position.symbol
            for position in open_positions
            if abs(matrix.get((intent.symbol, position.symbol), 0.0)) > self.limits.max_correlation
        }
        if not cluster_symbols:
            return quantity, None

        # Treat the correlated cluster as one combined position by reducing the candidate size
        # in proportion to the number of positions already in the cluster.
        reduction = 1.0 / (len(cluster_symbols) + 1.0)
        return quantity * reduction, "correlation_cluster_size_reduced"

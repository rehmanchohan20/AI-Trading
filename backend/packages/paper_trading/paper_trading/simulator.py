from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Mapping

from trading_core.models import FeeSchedule, OrderIntent, OrderType, TradeSide


UTC = timezone.utc


@dataclass
class PaperFill:
    symbol: str
    side: TradeSide
    quantity: float
    average_price: float
    fee: float
    latency_ms: int
    partial: bool
    timestamp: datetime


@dataclass
class PaperAccount:
    equity: float
    cash: float
    positions: dict[str, float] = field(default_factory=dict)
    average_prices: dict[str, float] = field(default_factory=dict)
    fees_paid: float = 0.0
    realized_pnl: float = 0.0


class PaperTradingSimulator:
    def __init__(self, *, account: PaperAccount, fee_schedule: FeeSchedule | None = None) -> None:
        self.account = account
        self.fee_schedule = fee_schedule or FeeSchedule()

    def execute(
        self,
        intent: OrderIntent,
        *,
        order_book: Mapping[str, float] | None = None,
        atr: float = 0.0,
        low_liquidity: bool = False,
    ) -> PaperFill:
        latency_ms = random.randint(50, 300)
        fill_ratio = random.uniform(0.25, 0.95) if low_liquidity and intent.order_type != OrderType.MARKET else 1.0
        filled_quantity = intent.quantity * fill_ratio
        partial = fill_ratio < 1.0
        price = self._fill_price(intent, order_book=order_book, atr=atr)
        notional = filled_quantity * price
        fee = notional * self.fee_schedule.taker_fee_rate

        if intent.side == TradeSide.BUY:
            if notional + fee > self.account.cash:
                raise ValueError("paper account has insufficient cash")
            old_qty = self.account.positions.get(intent.symbol, 0.0)
            old_avg = self.account.average_prices.get(intent.symbol, 0.0)
            new_qty = old_qty + filled_quantity
            self.account.average_prices[intent.symbol] = (
                ((old_qty * old_avg) + (filled_quantity * price)) / new_qty if new_qty else 0.0
            )
            self.account.positions[intent.symbol] = new_qty
            self.account.cash -= notional + fee
        else:
            held = self.account.positions.get(intent.symbol, 0.0)
            if filled_quantity > held:
                raise ValueError("paper account cannot sell more than current long position")
            avg = self.account.average_prices.get(intent.symbol, price)
            self.account.realized_pnl += (price - avg) * filled_quantity - fee
            self.account.positions[intent.symbol] = held - filled_quantity
            if self.account.positions[intent.symbol] <= 1e-12:
                self.account.positions.pop(intent.symbol, None)
                self.account.average_prices.pop(intent.symbol, None)
            self.account.cash += notional - fee

        self.account.fees_paid += fee
        self.mark_to_market({intent.symbol: price})
        return PaperFill(
            symbol=intent.symbol,
            side=intent.side,
            quantity=filled_quantity,
            average_price=price,
            fee=fee,
            latency_ms=latency_ms,
            partial=partial,
            timestamp=datetime.now(UTC) + timedelta(milliseconds=latency_ms),
        )

    def mark_to_market(self, prices: Mapping[str, float]) -> float:
        position_value = 0.0
        for symbol, quantity in self.account.positions.items():
            position_value += quantity * prices.get(symbol, self.account.average_prices.get(symbol, 0.0))
        self.account.equity = self.account.cash + position_value
        return self.account.equity

    def _fill_price(
        self,
        intent: OrderIntent,
        *,
        order_book: Mapping[str, float] | None,
        atr: float,
    ) -> float:
        if order_book:
            bid = order_book.get("bid")
            ask = order_book.get("ask")
            if intent.side == TradeSide.BUY and ask:
                return ask
            if intent.side == TradeSide.SELL and bid:
                return bid
        atr_slippage = (atr / intent.estimated_price) * random.uniform(0.05, 0.20) if atr > 0 else 0.0005
        if intent.side == TradeSide.BUY:
            return intent.estimated_price * (1.0 + atr_slippage)
        return intent.estimated_price * (1.0 - atr_slippage)


class ParityMonitor:
    def evaluate(
        self,
        *,
        backtest_sharpe: float,
        paper_sharpe: float,
        backtest_net_pnl: float,
        paper_net_pnl: float,
        consecutive_days: int,
    ) -> tuple[bool, tuple[str, ...]]:
        failures: list[str] = []
        if consecutive_days < 30:
            failures.append("paper_trading_less_than_30_consecutive_days")
        if self._gap(backtest_sharpe, paper_sharpe) > 0.25:
            failures.append("paper_sharpe_gap_exceeds_25_percent")
        if self._gap(backtest_net_pnl, paper_net_pnl) > 0.25:
            failures.append("paper_pnl_gap_exceeds_25_percent")
        return not failures, tuple(failures)

    def should_pause_for_metric_drift(self, *, backtest_sharpe: float, paper_sharpe: float) -> bool:
        return self._gap(backtest_sharpe, paper_sharpe) > 0.20

    def _gap(self, baseline: float, observed: float) -> float:
        if baseline == 0:
            return 0.0 if observed == 0 else 1.0
        return abs(observed - baseline) / abs(baseline)

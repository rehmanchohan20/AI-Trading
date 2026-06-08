from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from trading_core.models import OrderIntent, OrderStatus


UTC = timezone.utc


class OrderTransitionError(ValueError):
    pass


@dataclass(frozen=True)
class OrderEvent:
    from_status: OrderStatus
    to_status: OrderStatus
    timestamp: datetime
    reason: str | None = None


class OrderStateMachine:
    terminal_states = {
        OrderStatus.FILLED,
        OrderStatus.CANCELLED,
        OrderStatus.REJECTED,
        OrderStatus.EXPIRED,
    }

    allowed: dict[OrderStatus, set[OrderStatus]] = {
        OrderStatus.PENDING: {OrderStatus.SUBMITTED, OrderStatus.REJECTED, OrderStatus.CANCELLED},
        OrderStatus.SUBMITTED: {OrderStatus.OPEN, OrderStatus.REJECTED, OrderStatus.CANCELLED, OrderStatus.EXPIRED},
        OrderStatus.OPEN: {OrderStatus.PARTIALLY_FILLED, OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.EXPIRED},
        OrderStatus.PARTIALLY_FILLED: {OrderStatus.PARTIALLY_FILLED, OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.EXPIRED},
        OrderStatus.FILLED: set(),
        OrderStatus.CANCELLED: set(),
        OrderStatus.REJECTED: set(),
        OrderStatus.EXPIRED: set(),
    }

    def __init__(self, *, status: OrderStatus = OrderStatus.PENDING, created_at: datetime | None = None) -> None:
        self.status = status
        self.created_at = created_at or datetime.now(UTC)
        self.history: list[OrderEvent] = []
        self.fill_quantity = 0.0
        self.average_fill_price = 0.0

    def transition(self, to_status: OrderStatus, *, reason: str | None = None) -> OrderEvent:
        if to_status not in self.allowed[self.status]:
            raise OrderTransitionError(f"invalid transition {self.status.value} -> {to_status.value}")
        event = OrderEvent(
            from_status=self.status,
            to_status=to_status,
            timestamp=datetime.now(UTC),
            reason=reason,
        )
        self.status = to_status
        self.history.append(event)
        return event

    def record_fill(self, *, quantity: float, price: float, final: bool = False) -> OrderEvent:
        if self.status not in {OrderStatus.OPEN, OrderStatus.PARTIALLY_FILLED}:
            raise OrderTransitionError("fills can only be recorded for OPEN or PARTIALLY_FILLED orders")
        if quantity <= 0 or price <= 0:
            raise ValueError("fill quantity and price must be positive")
        previous_notional = self.average_fill_price * self.fill_quantity
        new_notional = previous_notional + quantity * price
        self.fill_quantity += quantity
        self.average_fill_price = new_notional / self.fill_quantity
        return self.transition(OrderStatus.FILLED if final else OrderStatus.PARTIALLY_FILLED, reason="fill")

    def expire_if_stale(self, *, now: datetime | None = None, max_open_age: timedelta = timedelta(minutes=5)) -> OrderEvent | None:
        current_time = now or datetime.now(UTC)
        if self.status in {OrderStatus.OPEN, OrderStatus.PARTIALLY_FILLED} and current_time - self.created_at > max_open_age:
            return self.transition(OrderStatus.EXPIRED, reason="open_order_exceeded_5_minutes")
        return None

    @staticmethod
    def duplicate_hash(intent: OrderIntent, *, bucket_seconds: int = 10) -> str:
        bucket = int(intent.timestamp.timestamp() // bucket_seconds)
        payload = f"{intent.symbol}|{intent.side.value}|{intent.quantity:.12f}|{intent.estimated_price:.12f}|{bucket}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

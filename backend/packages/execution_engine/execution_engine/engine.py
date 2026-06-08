from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from order_state import OrderStateMachine
from trading_core.models import OrderIntent, OrderStatus, RiskDecision


UTC = timezone.utc


class ExecutionRejected(ValueError):
    pass


@dataclass(frozen=True)
class ExecutionPlan:
    intent: OrderIntent
    duplicate_hash: str
    status: OrderStatus
    created_at: datetime
    risk_reasons: tuple[str, ...]


class ExecutionEngine:
    def __init__(self, *, duplicate_window: timedelta = timedelta(seconds=10)) -> None:
        self.duplicate_window = duplicate_window
        self._recent_hashes: dict[str, datetime] = {}
        self._orders: dict[str, OrderStateMachine] = {}

    def prepare_order(self, intent: OrderIntent, risk_decision: RiskDecision, *, now: datetime | None = None) -> ExecutionPlan:
        current_time = now or datetime.now(UTC)
        self._purge_old_hashes(current_time)

        if not risk_decision.approved:
            reasons = ", ".join(risk_decision.reasons) or "risk_check_failed"
            raise ExecutionRejected(f"order blocked by risk engine: {reasons}")

        adjusted_intent = OrderIntent(
            symbol=intent.symbol,
            side=intent.side,
            order_type=intent.order_type,
            quantity=risk_decision.adjusted_quantity,
            estimated_price=intent.estimated_price,
            strategy_id=intent.strategy_id,
            confidence=intent.confidence,
            limit_price=intent.limit_price,
            stop_price=intent.stop_price,
            timestamp=intent.timestamp,
        )
        duplicate_hash = OrderStateMachine.duplicate_hash(adjusted_intent, bucket_seconds=int(self.duplicate_window.total_seconds()))
        if duplicate_hash in self._recent_hashes:
            raise ExecutionRejected("duplicate_order_within_10_second_window")

        machine = OrderStateMachine(created_at=current_time)
        machine.transition(OrderStatus.SUBMITTED, reason="risk_approved")
        self._recent_hashes[duplicate_hash] = current_time
        self._orders[duplicate_hash] = machine

        return ExecutionPlan(
            intent=adjusted_intent,
            duplicate_hash=duplicate_hash,
            status=machine.status,
            created_at=current_time,
            risk_reasons=risk_decision.reasons,
        )

    def acknowledge_open(self, duplicate_hash: str) -> OrderStatus:
        machine = self._machine(duplicate_hash)
        machine.transition(OrderStatus.OPEN, reason="exchange_acknowledged")
        return machine.status

    def record_fill(self, duplicate_hash: str, *, quantity: float, price: float, final: bool) -> OrderStatus:
        machine = self._machine(duplicate_hash)
        machine.record_fill(quantity=quantity, price=price, final=final)
        return machine.status

    def reject(self, duplicate_hash: str, *, reason: str) -> OrderStatus:
        machine = self._machine(duplicate_hash)
        machine.transition(OrderStatus.REJECTED, reason=reason)
        return machine.status

    def expire_stale_orders(self, *, now: datetime | None = None, max_open_age: timedelta = timedelta(minutes=5)) -> tuple[str, ...]:
        expired: list[str] = []
        current_time = now or datetime.now(UTC)
        for duplicate_hash, machine in self._orders.items():
            event = machine.expire_if_stale(now=current_time, max_open_age=max_open_age)
            if event is not None:
                expired.append(duplicate_hash)
        return tuple(expired)

    def status(self, duplicate_hash: str) -> OrderStatus:
        return self._machine(duplicate_hash).status

    def _machine(self, duplicate_hash: str) -> OrderStateMachine:
        machine = self._orders.get(duplicate_hash)
        if machine is None:
            raise KeyError(f"unknown order hash {duplicate_hash}")
        return machine

    def _purge_old_hashes(self, now: datetime) -> None:
        expired = [key for key, seen_at in self._recent_hashes.items() if now - seen_at > self.duplicate_window]
        for key in expired:
            self._recent_hashes.pop(key, None)

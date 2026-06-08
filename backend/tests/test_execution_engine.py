import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for package in (ROOT / "packages").iterdir():
    sys.path.insert(0, str(package))

from execution_engine import ExecutionEngine, ExecutionRejected, PositionReconciler
from trading_core.models import OrderIntent, OrderStatus, OrderType, RiskDecision, TradeSide


UTC = timezone.utc


class ExecutionEngineTests(unittest.TestCase):
    def intent(self) -> OrderIntent:
        return OrderIntent(
            symbol="BTC/USDT",
            side=TradeSide.BUY,
            order_type=OrderType.MARKET,
            quantity=1,
            estimated_price=100,
            strategy_id="s1",
            timestamp=datetime(2026, 1, 1, 0, 0, 5, tzinfo=UTC),
        )

    def test_prepare_order_requires_risk_approval(self) -> None:
        engine = ExecutionEngine()
        with self.assertRaises(ExecutionRejected):
            engine.prepare_order(
                self.intent(),
                RiskDecision(False, 0, ("daily_drawdown_circuit_breaker",)),
                now=datetime(2026, 1, 1, tzinfo=UTC),
            )

    def test_duplicate_order_is_rejected_within_window(self) -> None:
        engine = ExecutionEngine()
        risk = RiskDecision(True, 1)
        engine.prepare_order(self.intent(), risk, now=datetime(2026, 1, 1, tzinfo=UTC))

        with self.assertRaises(ExecutionRejected):
            engine.prepare_order(self.intent(), risk, now=datetime(2026, 1, 1, 0, 0, 6, tzinfo=UTC))

    def test_order_lifecycle_requires_explicit_fill(self) -> None:
        engine = ExecutionEngine()
        plan = engine.prepare_order(self.intent(), RiskDecision(True, 1), now=datetime(2026, 1, 1, tzinfo=UTC))

        self.assertEqual(plan.status, OrderStatus.SUBMITTED)
        self.assertEqual(engine.acknowledge_open(plan.duplicate_hash), OrderStatus.OPEN)
        self.assertEqual(engine.record_fill(plan.duplicate_hash, quantity=0.4, price=100, final=False), OrderStatus.PARTIALLY_FILLED)
        self.assertEqual(engine.record_fill(plan.duplicate_hash, quantity=0.6, price=101, final=True), OrderStatus.FILLED)


class ReconciliationTests(unittest.TestCase):
    def test_position_mismatch_halts_new_trades(self) -> None:
        report = PositionReconciler().reconcile_positions(
            internal_quantities={"BTC/USDT": 0.1},
            exchange_quantities={"BTC/USDT": 0.2},
        )

        self.assertFalse(report.matched)
        self.assertTrue(report.should_halt_new_trades)

    def test_small_pnl_match_does_not_halt(self) -> None:
        report = PositionReconciler().reconcile_realized_pnl(internal_pnl=100.00, exchange_pnl=100.05)

        self.assertTrue(report.matched)
        self.assertFalse(report.should_halt_new_trades)


if __name__ == "__main__":
    unittest.main()

import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for package in (ROOT / "packages").iterdir():
    sys.path.insert(0, str(package))

from order_state import OrderStateMachine, OrderTransitionError
from trading_core.models import OrderIntent, OrderStatus, OrderType, TradeSide


class OrderStateTests(unittest.TestCase):
    def test_valid_fill_path_tracks_average_price(self) -> None:
        machine = OrderStateMachine()
        machine.transition(OrderStatus.SUBMITTED)
        machine.transition(OrderStatus.OPEN)
        machine.record_fill(quantity=1, price=100)
        machine.record_fill(quantity=1, price=110, final=True)

        self.assertEqual(machine.status, OrderStatus.FILLED)
        self.assertEqual(machine.fill_quantity, 2)
        self.assertEqual(machine.average_fill_price, 105)

    def test_invalid_transition_raises(self) -> None:
        machine = OrderStateMachine()
        with self.assertRaises(OrderTransitionError):
            machine.transition(OrderStatus.FILLED)

    def test_duplicate_hash_buckets_orders(self) -> None:
        intent = OrderIntent(
            symbol="BTC/USDT",
            side=TradeSide.BUY,
            order_type=OrderType.MARKET,
            quantity=1,
            estimated_price=100,
            strategy_id="s1",
            timestamp=datetime(2026, 1, 1, 0, 0, 5, tzinfo=timezone.utc),
        )
        same_bucket = OrderIntent(
            symbol="BTC/USDT",
            side=TradeSide.BUY,
            order_type=OrderType.MARKET,
            quantity=1,
            estimated_price=100,
            strategy_id="s1",
            timestamp=datetime(2026, 1, 1, 0, 0, 9, tzinfo=timezone.utc),
        )

        self.assertEqual(OrderStateMachine.duplicate_hash(intent), OrderStateMachine.duplicate_hash(same_bucket))

    def test_open_order_expires_after_five_minutes(self) -> None:
        machine = OrderStateMachine(created_at=datetime(2026, 1, 1, tzinfo=timezone.utc))
        machine.transition(OrderStatus.SUBMITTED)
        machine.transition(OrderStatus.OPEN)
        event = machine.expire_if_stale(now=datetime(2026, 1, 1, 0, 6, tzinfo=timezone.utc))

        self.assertIsNotNone(event)
        self.assertEqual(machine.status, OrderStatus.EXPIRED)


if __name__ == "__main__":
    unittest.main()

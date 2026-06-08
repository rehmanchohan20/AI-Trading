import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for package in (ROOT / "packages").iterdir():
    sys.path.insert(0, str(package))

from fee_drag import FeeDragAnalyzer
from trading_core.models import Trade, TradeSide


class FeeDragTests(unittest.TestCase):
    def test_rejects_strategy_when_fee_drag_exceeds_threshold(self) -> None:
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        trades = [
            Trade(
                symbol="BTC/USDT",
                side=TradeSide.BUY,
                entry_price=100,
                exit_price=101,
                quantity=1,
                entry_time=now,
                exit_time=now,
                fees=0.5,
            )
        ]

        result = FeeDragAnalyzer().analyze(trades, average_reward_risk=1.5, trades_per_year=100)

        self.assertFalse(result.viable)
        self.assertEqual(result.rejection_reason, "fee_drag_exceeds_30_percent_of_gross_pnl")


if __name__ == "__main__":
    unittest.main()

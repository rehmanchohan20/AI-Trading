import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for package in (ROOT / "packages").iterdir():
    sys.path.insert(0, str(package))

from portfolio_management import PortfolioService
from trading_core.models import Position, Trade, TradeSide


UTC = timezone.utc


class PortfolioManagementTests(unittest.TestCase):
    def test_metrics_separate_realized_unrealized_fees_and_funding(self) -> None:
        now = datetime(2026, 1, 1, tzinfo=UTC)
        trades = [
            Trade("BTC/USDT", TradeSide.BUY, 100, 110, 1, now, now + timedelta(hours=1), fees=1, funding_cost=0.2),
            Trade("ETH/USDT", TradeSide.BUY, 100, 95, 1, now, now + timedelta(hours=2), fees=1, funding_cost=0.1),
        ]
        positions = [
            Position("SOL/USDT", TradeSide.BUY, 2, 50, 55, 110, unrealized_pnl=10),
        ]
        snapshot = PortfolioService().snapshot(
            cash=900,
            positions=positions,
            trades=trades,
            equity_curve=[1000, 1010, 1005, 1020],
        )
        metrics = PortfolioService().metrics(snapshot)

        self.assertAlmostEqual(metrics.equity, 1010)
        self.assertAlmostEqual(metrics.realized_pnl, 10 - 1.2 - 5 - 1.1)
        self.assertAlmostEqual(metrics.unrealized_pnl, 10)
        self.assertAlmostEqual(metrics.fees, 2)
        self.assertAlmostEqual(metrics.funding_cost, 0.3)
        self.assertEqual(metrics.win_rate, 0.5)


if __name__ == "__main__":
    unittest.main()

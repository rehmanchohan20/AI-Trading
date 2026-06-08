import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for package in (ROOT / "packages").iterdir():
    sys.path.insert(0, str(package))

from risk_management.engine import AccountState, RiskManagementEngine
from trading_core.models import OrderIntent, OrderType, RiskLimits, TradeSide


class RiskManagementTests(unittest.TestCase):
    def test_blocks_accounts_below_minimum_live_threshold(self) -> None:
        engine = RiskManagementEngine(RiskLimits(min_live_account_usd=50))
        decision = engine.validate_order(
            OrderIntent(
                symbol="BTC/USDT",
                side=TradeSide.BUY,
                order_type=OrderType.MARKET,
                quantity=0.001,
                estimated_price=40_000,
                strategy_id="s1",
            ),
            account=AccountState(
                equity=49,
                daily_drawdown=0,
                weekly_drawdown=0,
                monthly_drawdown=0,
                open_trade_count=0,
                total_notional_exposure=0,
            ),
            open_positions=[],
        )

        self.assertFalse(decision.approved)
        self.assertIn("account_below_minimum_viable_live_threshold", decision.reasons)

    def test_warning_drawdown_halves_quantity_without_hard_fail(self) -> None:
        engine = RiskManagementEngine()
        decision = engine.validate_order(
            OrderIntent(
                symbol="BTC/USDT",
                side=TradeSide.BUY,
                order_type=OrderType.MARKET,
                quantity=0.01,
                estimated_price=1000,
                strategy_id="s1",
            ),
            account=AccountState(
                equity=1000,
                daily_drawdown=0.041,
                weekly_drawdown=0,
                monthly_drawdown=0,
                open_trade_count=0,
                total_notional_exposure=0,
            ),
            open_positions=[],
        )

        self.assertTrue(decision.approved)
        self.assertAlmostEqual(decision.adjusted_quantity, 0.005)


if __name__ == "__main__":
    unittest.main()

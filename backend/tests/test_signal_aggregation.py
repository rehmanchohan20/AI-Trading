import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for package in (ROOT / "packages").iterdir():
    sys.path.insert(0, str(package))

from signal_aggregation import ModelVote, SignalAggregationEngine
from trading_core.models import SignalAction


class SignalAggregationTests(unittest.TestCase):
    def test_confidence_below_threshold_forces_hold(self) -> None:
        result = SignalAggregationEngine(confidence_threshold=65).aggregate(
            symbol="BTC/USDT",
            horizon="1h",
            votes=[
                ModelVote("trend", 0.62, 0.2, 0.18, 62, "Trend is constructive"),
                ModelVote("regime", 0.55, 0.2, 0.25, 55, "Bull regime weak"),
            ],
        )

        self.assertEqual(result.signal.action, SignalAction.HOLD)
        self.assertLess(result.signal.confidence, 65)

    def test_drift_reduces_weight_and_confident_buy_survives(self) -> None:
        result = SignalAggregationEngine(confidence_threshold=65).aggregate(
            symbol="ETH/USDT",
            horizon="4h",
            votes=[
                ModelVote("trend", 0.85, 0.05, 0.10, 85, "EMA stack aligned", 0.58, 0.50),
                ModelVote("regime", 0.70, 0.10, 0.20, 70, "Bull regime active"),
                ModelVote("sentiment", 0.20, 0.60, 0.20, 60, "Sentiment drifted", drift_detected=True),
            ],
        )

        self.assertEqual(result.signal.action, SignalAction.BUY)
        self.assertGreaterEqual(result.signal.confidence, 65)
        self.assertLess(result.weights["sentiment"], result.weights["trend"])


if __name__ == "__main__":
    unittest.main()

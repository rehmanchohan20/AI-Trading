import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for package in (ROOT / "packages").iterdir():
    sys.path.insert(0, str(package))

from data_validation import DataQualityValidator
from trading_core.models import Candle


UTC = timezone.utc


def candle(minute: int, close: float, volume: float = 10.0) -> Candle:
    return Candle(
        symbol="BTC/USDT",
        exchange="binance_spot",
        timeframe="1m",
        timestamp=datetime(2026, 1, 1, 0, minute, tzinfo=UTC),
        open=close,
        high=close + 1,
        low=close - 1,
        close=close,
        volume=volume,
    )


class DataValidationTests(unittest.TestCase):
    def test_dead_feed_suppresses_quality(self) -> None:
        candles = [candle(i, 100 + i) for i in range(10)]
        result = DataQualityValidator().validate_latest(
            candles,
            expected_interval=timedelta(minutes=1),
            now=datetime(2026, 1, 1, 0, 20, tzinfo=UTC),
        )

        self.assertTrue(result.suppressed)
        self.assertIn("dead_feed", result.issues)

    def test_gap_detection_records_missing_bars(self) -> None:
        candles = [candle(0, 100), candle(1, 101), candle(5, 102)]
        gaps = DataQualityValidator().find_missing_bars(candles, timedelta(minutes=1))

        self.assertEqual(len(gaps), 3)


if __name__ == "__main__":
    unittest.main()

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for package in (ROOT / "packages").iterdir():
    sys.path.insert(0, str(package))

from alerting import AlertPriority, AlertRouter, InMemoryAlertChannel


class AlertingTests(unittest.TestCase):
    def test_critical_drawdown_routes_to_all_configured_channels(self) -> None:
        channels = [InMemoryAlertChannel(name) for name in ("email", "telegram", "discord", "push")]
        router = AlertRouter(channels)
        alert = router.drawdown_alert(daily_drawdown=0.051, strategy_id="s1")

        self.assertIsNotNone(alert)
        assert alert is not None
        delivered = router.route(alert)

        self.assertEqual(alert.priority, AlertPriority.CRITICAL)
        self.assertEqual(set(delivered), {"email", "telegram", "discord", "push"})

    def test_data_quality_alert_only_when_below_threshold(self) -> None:
        router = AlertRouter([])

        self.assertIsNone(router.data_quality_alert(symbol="BTC/USDT", quality_score=70))
        self.assertIsNotNone(router.data_quality_alert(symbol="BTC/USDT", quality_score=69))


if __name__ == "__main__":
    unittest.main()

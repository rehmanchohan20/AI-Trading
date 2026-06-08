import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for package in (ROOT / "packages").iterdir():
    sys.path.insert(0, str(package))

from tax_reporting import TaxLot, TaxLotBook


UTC = timezone.utc


class TaxReportingTests(unittest.TestCase):
    def test_fifo_disposal_realizes_oldest_lots_first(self) -> None:
        book = TaxLotBook()
        book.acquire(TaxLot("BTC", 1.0, 100.0, datetime(2026, 1, 1, tzinfo=UTC)))
        book.acquire(TaxLot("BTC", 1.0, 120.0, datetime(2026, 1, 2, tzinfo=UTC)))

        realized = book.dispose_fifo(
            symbol="BTC",
            quantity=1.5,
            proceeds=180.0,
            disposal_date=datetime(2026, 1, 3, tzinfo=UTC),
        )

        self.assertEqual(len(realized), 2)
        self.assertAlmostEqual(realized[0].quantity, 1.0)
        self.assertAlmostEqual(realized[0].cost_basis, 100.0)
        self.assertAlmostEqual(realized[1].quantity, 0.5)
        self.assertAlmostEqual(realized[1].cost_basis, 60.0)
        self.assertAlmostEqual(book.lots[0].quantity, 0.5)


if __name__ == "__main__":
    unittest.main()

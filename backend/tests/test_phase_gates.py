import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for package in (ROOT / "packages").iterdir():
    sys.path.insert(0, str(package))

from trading_core.phase_gates import PhaseGateEvaluator


class PhaseGateTests(unittest.TestCase):
    def test_phase_1_gate_passes_only_with_all_evidence(self) -> None:
        result = PhaseGateEvaluator().evaluate_phase_1_to_2(
            sharpe=1.1,
            max_drawdown=0.12,
            fee_adjusted_win_rate=0.53,
            trade_count=250,
            paper_days=30,
            paper_parity_gap=0.20,
            leakage_confirmed=False,
        )

        self.assertTrue(result.passed)
        self.assertTrue(result.next_phase_allowed)
        self.assertEqual(result.failed_criteria, ())

    def test_phase_1_gate_fails_closed_on_missing_or_bad_evidence(self) -> None:
        result = PhaseGateEvaluator().evaluate_phase_1_to_2(
            sharpe=None,
            max_drawdown=0.2,
            fee_adjusted_win_rate=0.5,
            trade_count=199,
            paper_days=29,
            paper_parity_gap=0.3,
            leakage_confirmed=True,
        )

        self.assertFalse(result.passed)
        self.assertIn("zero_data_leakage_must_be_confirmed", result.failed_criteria)


if __name__ == "__main__":
    unittest.main()

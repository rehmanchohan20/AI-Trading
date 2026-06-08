from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from trading_core.phase_gates import PhaseGateEvaluation, PhaseGateEvaluator


@dataclass(frozen=True)
class DriftReport:
    psi: float
    drift_detected: bool
    reason: str | None = None


class PopulationStabilityIndex:
    def calculate(self, expected: Sequence[float], actual: Sequence[float], *, buckets: int = 10) -> DriftReport:
        if not expected or not actual:
            return DriftReport(psi=0.0, drift_detected=False)
        minimum = min(min(expected), min(actual))
        maximum = max(max(expected), max(actual))
        if minimum == maximum:
            return DriftReport(psi=0.0, drift_detected=False)

        width = (maximum - minimum) / buckets
        psi = 0.0
        for bucket in range(buckets):
            low = minimum + bucket * width
            high = maximum if bucket == buckets - 1 else low + width
            expected_pct = self._bucket_pct(expected, low, high, include_high=bucket == buckets - 1)
            actual_pct = self._bucket_pct(actual, low, high, include_high=bucket == buckets - 1)
            expected_pct = max(expected_pct, 0.0001)
            actual_pct = max(actual_pct, 0.0001)
            psi += (actual_pct - expected_pct) * _safe_log(actual_pct / expected_pct)

        return DriftReport(
            psi=psi,
            drift_detected=psi > 0.2,
            reason="psi_above_0_2" if psi > 0.2 else None,
        )

    def _bucket_pct(self, values: Sequence[float], low: float, high: float, *, include_high: bool) -> float:
        if include_high:
            count = sum(1 for value in values if low <= value <= high)
        else:
            count = sum(1 for value in values if low <= value < high)
        return count / len(values)


class ModelPromotionGate:
    def __init__(self, evaluator: PhaseGateEvaluator | None = None) -> None:
        self.evaluator = evaluator or PhaseGateEvaluator()

    def assert_can_start_phase_2_training(self, phase_1_evaluation: PhaseGateEvaluation) -> None:
        self.evaluator.assert_phase_1_passed(phase_1_evaluation)

    def can_promote_shadow_model(
        self,
        *,
        forward_sharpe: float,
        live_accuracy: float,
        backtest_live_gap: float,
        drift_detected: bool,
        shadow_days: int,
    ) -> tuple[bool, tuple[str, ...]]:
        failures: list[str] = []
        if forward_sharpe <= 0.8:
            failures.append("forward_sharpe_must_exceed_0_8")
        if live_accuracy <= 0.54:
            failures.append("live_accuracy_must_exceed_54_percent")
        if backtest_live_gap >= 0.30:
            failures.append("backtest_live_gap_must_be_below_30_percent")
        if drift_detected:
            failures.append("model_drift_detected")
        if shadow_days < 14:
            failures.append("shadow_testing_must_run_14_days")
        return not failures, tuple(failures)


def _safe_log(value: float) -> float:
    # Small inline approximation is enough here and keeps the package stdlib-only.
    import math

    return math.log(value)

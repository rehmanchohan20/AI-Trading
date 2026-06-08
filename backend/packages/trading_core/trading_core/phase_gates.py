from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PhaseGateEvaluation:
    passed: bool
    failed_criteria: tuple[str, ...]
    next_phase_allowed: bool


class PhaseGateEvaluator:
    """Evaluates quantitative phase gates and fails closed on missing evidence."""

    def evaluate_phase_1_to_2(
        self,
        *,
        sharpe: float | None,
        max_drawdown: float | None,
        fee_adjusted_win_rate: float | None,
        trade_count: int | None,
        paper_days: int | None,
        paper_parity_gap: float | None,
        leakage_confirmed: bool | None,
    ) -> PhaseGateEvaluation:
        failures: list[str] = []

        if sharpe is None or sharpe <= 1.0:
            failures.append("out_of_sample_sharpe_must_exceed_1_0")
        if max_drawdown is None or max_drawdown >= 0.15:
            failures.append("max_drawdown_must_be_below_15_percent")
        if fee_adjusted_win_rate is None or fee_adjusted_win_rate <= 0.52:
            failures.append("fee_adjusted_win_rate_must_exceed_52_percent")
        if trade_count is None or trade_count < 200:
            failures.append("at_least_200_trades_required")
        if paper_days is None or paper_days < 30:
            failures.append("paper_trading_must_cover_30_consecutive_days")
        if paper_parity_gap is None or paper_parity_gap > 0.25:
            failures.append("paper_backtest_parity_gap_must_be_25_percent_or_less")
        if leakage_confirmed is None or leakage_confirmed:
            failures.append("zero_data_leakage_must_be_confirmed")

        passed = not failures
        return PhaseGateEvaluation(
            passed=passed,
            failed_criteria=tuple(failures),
            next_phase_allowed=passed,
        )

    def assert_phase_1_passed(self, evaluation: PhaseGateEvaluation) -> None:
        if not evaluation.passed:
            joined = ", ".join(evaluation.failed_criteria)
            raise PermissionError(f"Phase 2 is blocked until Phase 1 passes: {joined}")

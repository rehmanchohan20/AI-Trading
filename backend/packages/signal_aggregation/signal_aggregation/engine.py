from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Mapping

from trading_core.models import Signal, SignalAction


UTC = timezone.utc


BASE_WEIGHTS = {
    "trend": 0.30,
    "regime": 0.20,
    "volume": 0.15,
    "sentiment": 0.15,
    "rl_agent": 0.20,
}


@dataclass(frozen=True)
class ModelVote:
    source: str
    buy_probability: float
    sell_probability: float
    hold_probability: float
    confidence: int
    explanation: str
    last_30_day_accuracy: float | None = None
    baseline_accuracy: float | None = None
    drift_detected: bool = False


@dataclass(frozen=True)
class SignalAggregationResult:
    signal: Signal
    weights: Mapping[str, float]
    source_contributions: Mapping[str, Mapping[str, float | str | int]]


class SignalAggregationEngine:
    def __init__(self, *, confidence_threshold: int = 65) -> None:
        self.confidence_threshold = confidence_threshold

    def aggregate(self, *, symbol: str, horizon: str, votes: list[ModelVote], timestamp: datetime | None = None) -> SignalAggregationResult:
        if not votes:
            raise ValueError("at least one model vote is required")

        weights = self._dynamic_weights(votes)
        buy = sum(vote.buy_probability * weights[vote.source] for vote in votes)
        sell = sum(vote.sell_probability * weights[vote.source] for vote in votes)
        hold = sum(vote.hold_probability * weights[vote.source] for vote in votes)

        action = self._action_from_probabilities(buy=buy, sell=sell, hold=hold)
        confidence = int(round(max(buy, sell, hold) * 100))
        if confidence < self.confidence_threshold:
            action = SignalAction.HOLD

        contributions = {
            vote.source: {
                "weight": round(weights[vote.source], 4),
                "confidence": vote.confidence,
                "explanation": vote.explanation,
            }
            for vote in votes
        }
        explanation = {
            "composite": {
                "buyProbability": round(buy, 4),
                "sellProbability": round(sell, 4),
                "holdProbability": round(hold, 4),
                "threshold": self.confidence_threshold,
            },
            "contributingFactors": contributions,
            "uncertainty": "Signal remains probabilistic and does not promise returns.",
        }

        return SignalAggregationResult(
            signal=Signal(
                symbol=symbol,
                action=action,
                confidence=confidence,
                horizon=horizon,
                timestamp=timestamp or datetime.now(UTC),
                explanation=explanation,
            ),
            weights=weights,
            source_contributions=contributions,
        )

    def _dynamic_weights(self, votes: list[ModelVote]) -> dict[str, float]:
        raw: dict[str, float] = {}
        for vote in votes:
            weight = BASE_WEIGHTS.get(vote.source, 0.0)
            if vote.last_30_day_accuracy is not None and vote.baseline_accuracy is not None:
                if vote.last_30_day_accuracy > vote.baseline_accuracy + 0.05:
                    weight *= 1.15
            if vote.drift_detected:
                weight *= 0.50
            raw[vote.source] = max(weight, 0.0)

        total = sum(raw.values())
        if total <= 0:
            equal = 1.0 / len(votes)
            return {vote.source: equal for vote in votes}
        return {source: weight / total for source, weight in raw.items()}

    def _action_from_probabilities(self, *, buy: float, sell: float, hold: float) -> SignalAction:
        if hold >= buy and hold >= sell:
            return SignalAction.HOLD
        if buy >= sell:
            return SignalAction.BUY
        return SignalAction.SELL

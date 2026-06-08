from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from statistics import mean, pstdev
from typing import Iterable, Sequence

from trading_core.models import Candle, DataQualityResult


@dataclass(frozen=True)
class ReconciliationResult:
    symbol: str
    timestamp: datetime
    consensus_mid_price: float
    volume_weighted_price: float
    divergence_events: tuple[str, ...]


class DataQualityValidator:
    def __init__(
        self,
        *,
        min_quality_score: int = 70,
        anomaly_sigma: float = 5.0,
        max_atr_spread_multiplier: float = 3.0,
        max_cross_exchange_divergence: float = 0.02,
    ) -> None:
        self.min_quality_score = min_quality_score
        self.anomaly_sigma = anomaly_sigma
        self.max_atr_spread_multiplier = max_atr_spread_multiplier
        self.max_cross_exchange_divergence = max_cross_exchange_divergence

    def validate_latest(
        self,
        candles: Sequence[Candle],
        *,
        expected_interval: timedelta,
        now: datetime,
        secondary_prices: Sequence[float] = (),
    ) -> DataQualityResult:
        if not candles:
            raise ValueError("at least one candle is required")

        latest = candles[-1]
        issues: list[str] = []
        score = 100

        if now - latest.timestamp > expected_interval * 2:
            issues.append("dead_feed")
            score -= 40

        if latest.volume == 0:
            issues.append("zero_volume")
            score -= 25

        atr = self._atr(candles[-15:])
        candle_spread = latest.high - latest.low
        if atr > 0 and candle_spread > self.max_atr_spread_multiplier * atr:
            issues.append("spread_exceeds_3x_atr")
            score -= 25

        closes = [c.close for c in candles[-60:]]
        if len(closes) >= 20:
            avg = mean(closes[:-1])
            deviation = pstdev(closes[:-1]) or 0.0
            if deviation and abs(latest.close - avg) > self.anomaly_sigma * deviation:
                issues.append("price_deviation_exceeds_5_sigma")
                score -= 30

        missing_bars = self.find_missing_bars(candles, expected_interval)
        if missing_bars:
            gap_count = len(missing_bars)
            issues.append(f"missing_bars:{gap_count}")
            score -= 10 if gap_count <= 3 else 35
            if gap_count > 3:
                issues.append("gap_exceeds_forward_fill_limit")

        for secondary_price in secondary_prices:
            if secondary_price <= 0:
                continue
            divergence = abs(latest.close - secondary_price) / secondary_price
            if divergence > self.max_cross_exchange_divergence:
                issues.append("cross_exchange_divergence_exceeds_2_percent")
                score -= 30
                break

        score = max(0, min(100, score))
        return DataQualityResult(
            symbol=latest.symbol,
            exchange=latest.exchange,
            timestamp=latest.timestamp,
            score=score,
            suppressed=score < self.min_quality_score,
            issues=tuple(issues),
        )

    def find_missing_bars(
        self,
        candles: Sequence[Candle],
        expected_interval: timedelta,
    ) -> tuple[datetime, ...]:
        missing: list[datetime] = []
        for previous, current in zip(candles, candles[1:]):
            gap = current.timestamp - previous.timestamp
            if gap <= expected_interval:
                continue
            intervals_missing = int(gap / expected_interval) - 1
            for index in range(intervals_missing):
                missing.append(previous.timestamp + expected_interval * (index + 1))
        return tuple(missing)

    def reconcile_cross_exchange(self, candles: Iterable[Candle]) -> ReconciliationResult:
        grouped = list(candles)
        if not grouped:
            raise ValueError("at least one candle is required for reconciliation")

        symbol = grouped[0].symbol
        timestamp = max(c.timestamp for c in grouped)
        mids = [(c.high + c.low) / 2 for c in grouped]
        total_volume = sum(max(c.volume, 0.0) for c in grouped)
        if total_volume == 0:
            volume_weighted = mean([c.close for c in grouped])
        else:
            volume_weighted = sum(c.close * c.volume for c in grouped) / total_volume

        consensus = mean(mids)
        events: list[str] = []
        for candle in grouped:
            if volume_weighted > 0:
                divergence = abs(candle.close - volume_weighted) / volume_weighted
                if divergence > self.max_cross_exchange_divergence:
                    events.append(f"{candle.exchange}:divergence>{self.max_cross_exchange_divergence:.2%}")

        return ReconciliationResult(
            symbol=symbol,
            timestamp=timestamp,
            consensus_mid_price=consensus,
            volume_weighted_price=volume_weighted,
            divergence_events=tuple(events),
        )

    def _atr(self, candles: Sequence[Candle]) -> float:
        if len(candles) < 2:
            return 0.0
        ranges: list[float] = []
        for previous, current in zip(candles, candles[1:]):
            ranges.append(
                max(
                    current.high - current.low,
                    abs(current.high - previous.close),
                    abs(current.low - previous.close),
                )
            )
        return mean(ranges) if ranges else 0.0

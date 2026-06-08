from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime
from math import sqrt
from statistics import mean, pstdev
from typing import Callable, Mapping, Sequence

from trading_core.models import Candle


@dataclass(frozen=True)
class FeatureRecord:
    symbol: str
    timestamp: datetime
    feature_name: str
    value: float
    version: str
    source_window_start: datetime
    source_window_end: datetime


@dataclass(frozen=True)
class LeakageAuditResult:
    leakage_confirmed: bool
    real_score: float
    shuffled_score: float
    reason: str | None = None


class FeatureEngineeringPipeline:
    def __init__(self, *, version: str) -> None:
        self.version = version

    def compute_at(
        self,
        candles: Sequence[Candle],
        index: int,
        *,
        order_book_top5: Mapping[str, float] | None = None,
        futures_features: Mapping[str, float] | None = None,
        temporal_features: Mapping[str, float] | None = None,
    ) -> tuple[FeatureRecord, ...]:
        if index < 0 or index >= len(candles):
            raise IndexError("index out of candle range")
        window = candles[: index + 1]
        current = window[-1]
        records: list[FeatureRecord] = []

        values = self._technical_values(window)
        if order_book_top5:
            bid_volume = order_book_top5.get("bid_volume_top5", 0.0)
            ask_volume = order_book_top5.get("ask_volume_top5", 0.0)
            values["order_book_imbalance_top5"] = bid_volume / ask_volume if ask_volume else 0.0
        if futures_features:
            values.update(futures_features)
        if temporal_features:
            values.update(temporal_features)

        source_start = window[0].timestamp
        for name, value in values.items():
            records.append(
                FeatureRecord(
                    symbol=current.symbol,
                    timestamp=current.timestamp,
                    feature_name=name,
                    value=float(value),
                    version=self.version,
                    source_window_start=source_start,
                    source_window_end=current.timestamp,
                )
            )
        return tuple(records)

    def assert_point_in_time(self, records: Sequence[FeatureRecord]) -> None:
        for record in records:
            if record.source_window_end > record.timestamp:
                raise ValueError(f"feature leakage detected for {record.feature_name}")

    def leakage_audit(
        self,
        *,
        features: Sequence[Mapping[str, float]],
        labels: Sequence[int],
        scorer: Callable[[Sequence[Mapping[str, float]], Sequence[int]], float],
    ) -> LeakageAuditResult:
        if len(features) != len(labels):
            raise ValueError("features and labels length mismatch")
        real_score = scorer(features, labels)
        shuffled = list(labels)
        random.shuffle(shuffled)
        shuffled_score = scorer(features, shuffled)
        leakage = real_score != 0 and abs(real_score - shuffled_score) / abs(real_score) <= 0.05
        return LeakageAuditResult(
            leakage_confirmed=leakage,
            real_score=real_score,
            shuffled_score=shuffled_score,
            reason="shuffled_label_performance_within_5_percent" if leakage else None,
        )

    def walk_forward_splits(
        self,
        candles: Sequence[Candle],
        *,
        train_size: int,
        test_size: int,
        gap_size: int,
    ) -> tuple[tuple[range, range], ...]:
        splits: list[tuple[range, range]] = []
        start = 0
        while start + train_size + gap_size + test_size <= len(candles):
            train = range(start, start + train_size)
            test_start = start + train_size + gap_size
            test = range(test_start, test_start + test_size)
            splits.append((train, test))
            start += test_size
        return tuple(splits)

    def _technical_values(self, candles: Sequence[Candle]) -> dict[str, float]:
        closes = [c.close for c in candles]
        highs = [c.high for c in candles]
        lows = [c.low for c in candles]
        volumes = [c.volume for c in candles]
        typical_prices = [(c.high + c.low + c.close) / 3 for c in candles]

        values: dict[str, float] = {}
        for period in (8, 21, 55, 200):
            values[f"ema_{period}"] = _ema(closes, period)
        for period in (20, 50, 200):
            values[f"sma_{period}"] = _sma(closes, period)
        values["rsi_14"] = _rsi(closes, 14)
        values["atr_14"] = _atr(highs, lows, closes, 14)
        values["realized_volatility_20"] = _realized_volatility(closes, 20)
        values["vwap"] = _vwap(typical_prices, volumes)

        macd_fast = _ema(closes, 12)
        macd_slow = _ema(closes, 26)
        values["macd"] = macd_fast - macd_slow

        sma20 = _sma(closes, 20)
        std20 = _std_tail(closes, 20)
        values["bollinger_upper_20"] = sma20 + 2 * std20
        values["bollinger_lower_20"] = sma20 - 2 * std20
        values["keltner_upper_20"] = sma20 + 2 * values["atr_14"]
        values["keltner_lower_20"] = sma20 - 2 * values["atr_14"]
        return values


def _sma(values: Sequence[float], period: int) -> float:
    tail = values[-period:]
    return mean(tail) if tail else 0.0


def _ema(values: Sequence[float], period: int) -> float:
    if not values:
        return 0.0
    alpha = 2 / (period + 1)
    ema = values[0]
    for value in values[1:]:
        ema = alpha * value + (1 - alpha) * ema
    return ema


def _rsi(closes: Sequence[float], period: int) -> float:
    if len(closes) < 2:
        return 50.0
    deltas = [current - previous for previous, current in zip(closes, closes[1:])]
    tail = deltas[-period:]
    gains = [delta for delta in tail if delta > 0]
    losses = [abs(delta) for delta in tail if delta < 0]
    avg_gain = mean(gains) if gains else 0.0
    avg_loss = mean(losses) if losses else 0.0
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def _atr(highs: Sequence[float], lows: Sequence[float], closes: Sequence[float], period: int) -> float:
    if len(closes) < 2:
        return 0.0
    ranges: list[float] = []
    for index in range(1, len(closes)):
        ranges.append(max(highs[index] - lows[index], abs(highs[index] - closes[index - 1]), abs(lows[index] - closes[index - 1])))
    return mean(ranges[-period:]) if ranges else 0.0


def _realized_volatility(closes: Sequence[float], period: int) -> float:
    if len(closes) < 2:
        return 0.0
    returns = [
        (current - previous) / previous
        for previous, current in zip(closes, closes[1:])
        if previous > 0
    ]
    tail = returns[-period:]
    return pstdev(tail) * sqrt(len(tail)) if len(tail) >= 2 else 0.0


def _vwap(prices: Sequence[float], volumes: Sequence[float]) -> float:
    total_volume = sum(volumes)
    if total_volume == 0:
        return prices[-1] if prices else 0.0
    return sum(price * volume for price, volume in zip(prices, volumes)) / total_volume


def _std_tail(values: Sequence[float], period: int) -> float:
    tail = values[-period:]
    return pstdev(tail) if len(tail) >= 2 else 0.0

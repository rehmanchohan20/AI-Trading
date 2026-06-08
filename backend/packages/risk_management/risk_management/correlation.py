from __future__ import annotations

from math import sqrt
from statistics import mean
from typing import Mapping, Sequence


def correlation(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right):
        raise ValueError("series lengths must match")
    if len(left) < 2:
        return 0.0

    left_mean = mean(left)
    right_mean = mean(right)
    numerator = sum((x - left_mean) * (y - right_mean) for x, y in zip(left, right))
    left_var = sum((x - left_mean) ** 2 for x in left)
    right_var = sum((y - right_mean) ** 2 for y in right)
    denominator = sqrt(left_var * right_var)
    if denominator == 0:
        return 0.0
    return numerator / denominator


def correlation_matrix(returns_by_symbol: Mapping[str, Sequence[float]]) -> dict[tuple[str, str], float]:
    symbols = sorted(returns_by_symbol)
    matrix: dict[tuple[str, str], float] = {}
    for left in symbols:
        for right in symbols:
            matrix[(left, right)] = 1.0 if left == right else correlation(returns_by_symbol[left], returns_by_symbol[right])
    return matrix


def beta_to_benchmark(asset_returns: Sequence[float], benchmark_returns: Sequence[float]) -> float:
    if len(asset_returns) != len(benchmark_returns):
        raise ValueError("series lengths must match")
    if len(asset_returns) < 2:
        return 0.0
    benchmark_mean = mean(benchmark_returns)
    asset_mean = mean(asset_returns)
    covariance = sum((a - asset_mean) * (b - benchmark_mean) for a, b in zip(asset_returns, benchmark_returns))
    variance = sum((b - benchmark_mean) ** 2 for b in benchmark_returns)
    if variance == 0:
        return 0.0
    return covariance / variance

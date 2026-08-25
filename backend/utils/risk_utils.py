"""
Shared numeric helpers for risk scoring calculations used by the Fusion
Engine. Kept separate from business logic so they are easy to unit test.
"""

from __future__ import annotations


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    """Clamp a value into the [low, high] range."""
    return max(low, min(high, value))


def normalize(value: float, min_val: float, max_val: float) -> float:
    """
    Normalize `value` into a 0-1 range given an expected [min_val, max_val]
    domain. Values outside the domain are clamped.
    """
    if max_val == min_val:
        return 0.0
    return clamp((value - min_val) / (max_val - min_val))


def weighted_average(pairs: list[tuple[float, float]]) -> float:
    """
    Compute a weighted average from a list of (value, weight) tuples.
    Returns 0.0 if total weight is zero.
    """
    total_weight = sum(w for _, w in pairs)
    if total_weight == 0:
        return 0.0
    return sum(v * w for v, w in pairs) / total_weight


def combine_risks(*risks: float) -> float:
    """
    Combine multiple independent 0-1 risk scores into a single overall
    score using a probabilistic "at least one danger" formula:

        combined = 1 - Π(1 - r_i)

    This means multiple moderate risks compound into a higher overall
    risk, rather than simply averaging them out.
    """
    remaining_safety = 1.0
    for r in risks:
        r = clamp(r)
        remaining_safety *= (1.0 - r)
    return clamp(1.0 - remaining_safety)

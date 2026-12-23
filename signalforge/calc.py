"""Reference telemetry maths. Every answer key comes from here, so each function is small and tested.

This is the examiner's copy. Your own copy lives in lab/calculator.py, where you write it yourself.
"""
from __future__ import annotations

import math
import statistics
from typing import Sequence


def avg_rate(start: float, end: float, seconds: float) -> float:
    """Average per-second change between two samples. For a counter this assumes no reset in between."""
    if seconds <= 0:
        raise ValueError("seconds must be positive")
    return (end - start) / seconds


def counter_increase(samples: Sequence[float]) -> float:
    """Total increase of a counter. A drop means the process restarted and counted up from zero again.

    This is Prometheus' reset handling without its extrapolation to the window edges.
    """
    total = 0.0
    for prev, cur in zip(samples, samples[1:]):
        total += cur - prev if cur >= prev else cur
    return total


def pct(part: float, whole: float) -> float:
    return 100.0 * part / whole


def drain_time(backlog: float, ingress: float, egress: float) -> float:
    """Seconds to empty a backlog: dQ/dt = ingress - egress. Infinite if the queue isn't shrinking."""
    return math.inf if egress <= ingress else backlog / (egress - ingress)


def histogram_quantile(q: float, buckets: Sequence[tuple[float, float]]) -> float:
    """Prometheus histogram_quantile: linear interpolation inside the bucket that holds rank q * total.

    `buckets` are (upper bound `le`, cumulative count), the last one with le = +Inf.
    """
    buckets = sorted(buckets)
    if not buckets or not math.isinf(buckets[-1][0]):
        raise ValueError("the last bucket must be le=+Inf")
    total = buckets[-1][1]
    if total == 0:
        return math.nan
    rank = q * total
    prev_le, prev_count = 0.0, 0.0
    for i, (le, count) in enumerate(buckets):
        if count >= rank:
            if math.isinf(le):
                return buckets[i - 1][0]   # can't interpolate into +Inf: Prometheus returns the last finite bound
            if i == 0 and le <= 0:
                return le
            return prev_le + (le - prev_le) * (rank - prev_count) / (count - prev_count)
        prev_le, prev_count = le, count
    return buckets[-2][0]


def serial_availability(avails: Sequence[float]) -> float:
    return math.prod(avails)


def parallel_availability(avails: Sequence[float]) -> float:
    """Redundant copies, assuming independent failures."""
    return 1 - math.prod(1 - a for a in avails)


def burn_rate(error_ratio: float, slo: float) -> float:
    return error_ratio / (1 - slo)


def bayes_posterior(prior: float, sensitivity: float, false_positive_rate: float) -> float:
    """P(real problem | alert fired)."""
    hit = sensitivity * prior
    return hit / (hit + false_positive_rate * (1 - prior))


def precision_recall_f1(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p, r = tp / (tp + fp), tp / (tp + fn)
    return p, r, 2 * p * r / (p + r)


def least_squares(xs: Sequence[float], ys: Sequence[float]) -> tuple[float, float]:
    """(slope, intercept) of the ordinary least-squares line."""
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    slope = sxy / sxx
    return slope, my - slope * mx


def expected_attempts(p_fail: float, retries: int) -> float:
    """Mean attempts per request with up to `retries` retries: sum of p^k for k = 0..retries."""
    return sum(p_fail ** k for k in range(retries + 1))


def mm1(arrival: float, service: float) -> tuple[float, float, float]:
    """M/M/1 queue: (utilisation rho, mean time in system W in seconds, mean number in system L)."""
    if arrival >= service:
        raise ValueError("unstable queue: arrival rate must be below service rate")
    rho = arrival / service
    return rho, 1 / (service - arrival), rho / (1 - rho)


def growth_days(rate_per_day: float, start: float, target: float) -> float:
    """Days for compound growth at `rate_per_day` (0.02 = 2%/day) to take `start` to `target`."""
    return math.log(target / start) / math.log(1 + rate_per_day)

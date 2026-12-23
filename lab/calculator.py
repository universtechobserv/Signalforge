"""Your SignalForge calculator: the hands-on deliverable for sessions 1-21, extended as the course goes on.

Rule 7: derive each formula by hand first, write it in the docstring with its units, then implement it.
Run the tests with `make sf-lab-test`, or tell the tutor "my calculator is ready" and it will run them.
Every function starts unimplemented on purpose; the tests fail until you write it.
"""
from __future__ import annotations

import math


# ---------------------------------------------------------------- phase 1 (sessions 1-21)

def average_rate(start: float, end: float, seconds: float) -> float:
    """Average per-second rate of a counter between two samples, assuming no reset. Units: <thing>/s."""
    raise NotImplementedError


def counter_increase(samples: list[float]) -> float:
    """Total increase of a counter across samples. A drop means the process restarted from zero."""
    raise NotImplementedError


def error_percentage(requests_start: float, requests_end: float, errors_start: float, errors_end: float) -> float:
    """Errors as a percentage of requests in the same window. Units: %."""
    raise NotImplementedError


def net_queue_growth(size_start: float, size_end: float, seconds: float) -> float:
    """Net growth of a queue gauge = ingress − egress. Units: items/s (negative when draining)."""
    raise NotImplementedError


def drain_time_seconds(backlog: float, ingress_per_s: float, egress_per_s: float) -> float:
    """Seconds to empty a backlog. Return math.inf when the queue isn't shrinking."""
    raise NotImplementedError


# ---------------------------------------------------------------- phase 2 (sessions 22-42)

def littles_law_in_flight(arrival_per_s: float, mean_latency_s: float) -> float:
    """Average number of requests in the system (L = λW). Unitless count."""
    raise NotImplementedError


def serial_availability(availabilities: list[float]) -> float:
    """Availability of components that must all work. Fractions in, fraction out."""
    raise NotImplementedError


# ---------------------------------------------------------------- phase 3 (sessions 43-63)

def histogram_quantile(q: float, buckets: list[tuple[float, float]]) -> float:
    """Prometheus-style quantile from cumulative (le, count) buckets; the last le is math.inf."""
    raise NotImplementedError


# ---------------------------------------------------------------- phase 4 (sessions 64-90)

def burn_rate(error_ratio: float, slo: float) -> float:
    """How many times faster than 'exactly on budget' the error budget is being spent."""
    raise NotImplementedError


__all__ = [name for name in dir() if not name.startswith("_") and name != "math"]

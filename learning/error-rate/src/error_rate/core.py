"""The logic. YOUR JOB: replace each `raise NotImplementedError` with real code.

A log line looks like:
    2026-12-03T10:00:02Z POST /pay 503 2001ms
    timestamp            method path status latency
"""


def parse_status(line: str) -> int | None:
    """Return the HTTP status code from one log line, or None if the line is broken.

    "2026-12-03T10:00:02Z POST /pay 503 2001ms"  ->  503
    "this line is broken"                        ->  None
    Hint: line.split() gives a list of words; the status is the 4th word (index 3).
          int("abc") raises ValueError, so use try/except.
    """
    raise NotImplementedError


def count_errors(statuses: list[int]) -> int:
    """How many statuses are server errors (500-599)? A 404 is the client's fault, not an error here."""
    raise NotImplementedError


def error_rate(statuses: list[int]) -> float:
    """Server errors as a percentage of all requests: errors / total * 100.

    No requests at all -> 0.0 (never divide by zero).
    """
    raise NotImplementedError


def slo_breached(rate_percent: float, slo_percent: float = 99.5) -> bool:
    """An SLO of 99.5% success allows an error budget of 100 - 99.5 = 0.5% errors.

    Breached when the error rate is MORE than that budget.
    """
    raise NotImplementedError

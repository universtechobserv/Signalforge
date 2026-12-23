"""Tests: they say what 'correct' means. Run them with:  pytest"""
import pytest

from error_rate.core import count_errors, error_rate, parse_status, slo_breached


def test_parse_status_good_line():
    assert parse_status("2026-12-03T10:00:02Z POST /pay 503 2001ms") == 503


@pytest.mark.parametrize("line", ["this line is broken", "", "2026-12-03T10:00:02Z GET /x abc 1ms"])
def test_parse_status_bad_line_is_none(line):
    assert parse_status(line) is None


def test_count_errors_only_5xx():
    assert count_errors([200, 404, 500, 503, 599, 600]) == 3


def test_error_rate():
    assert error_rate([200, 200, 200, 500]) == 25.0


def test_error_rate_no_requests():
    assert error_rate([]) == 0.0


def test_slo():
    assert slo_breached(0.6) is True
    assert slo_breached(0.5) is False      # exactly on budget is still ok
    assert slo_breached(2.0, slo_percent=97.0) is False

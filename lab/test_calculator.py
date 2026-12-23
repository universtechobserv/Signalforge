"""Tests for your calculator. Expected values are worked out by hand in the comments, so you can check them too.

Add your own edge cases as you go; the tutor will ask you to defend them in session 21.
"""
import math

import pytest

import calculator as c


# ---------------------------------------------------------------- phase 1
def test_average_rate_first_exercise():
    # (156,000 − 120,000) / 300 s = 120 req/s
    assert c.average_rate(120_000, 156_000, 300) == pytest.approx(120)


def test_counter_increase_handles_reset():
    # 100→160 (+60), 160→40 restart (+40), 40→90 (+50) = 150
    assert c.counter_increase([100, 160, 40, 90]) == pytest.approx(150)


def test_counter_increase_without_reset_is_last_minus_first():
    assert c.counter_increase([10, 20, 35]) == pytest.approx(25)


def test_error_percentage_first_exercise():
    # 180 errors / 36,000 requests × 100 = 0.5 %
    assert c.error_percentage(120_000, 156_000, 600, 780) == pytest.approx(0.5)


def test_net_queue_growth_can_be_negative():
    # (4,800 − 1,200) / 300 = 12 items/s ; (600 − 1,200) / 300 = −2 items/s
    assert c.net_queue_growth(1_200, 4_800, 300) == pytest.approx(12)
    assert c.net_queue_growth(1_200, 600, 300) == pytest.approx(-2)


def test_drain_time():
    # 90,000 / (2,000 − 1,500) = 180 s
    assert c.drain_time_seconds(90_000, 1_500, 2_000) == pytest.approx(180)


def test_drain_time_never_drains():
    assert c.drain_time_seconds(1_000, 2_000, 2_000) == math.inf


# ---------------------------------------------------------------- phase 2
def test_littles_law():
    # 800 req/s × 0.25 s = 200 in flight
    assert c.littles_law_in_flight(800, 0.25) == pytest.approx(200)


def test_serial_availability():
    # 0.999 × 0.995 × 0.9999 = 0.99390...
    assert c.serial_availability([0.999, 0.995, 0.9999]) == pytest.approx(0.999 * 0.995 * 0.9999)


# ---------------------------------------------------------------- phase 3
def test_histogram_quantile_interpolates():
    # total 100, rank 0.95×100 = 95 → bucket le=0.5 (90→100); 0.25 + 0.25 × (95−90)/(100−90) = 0.375 s
    buckets = [(0.1, 50), (0.25, 90), (0.5, 100), (math.inf, 100)]
    assert c.histogram_quantile(0.95, buckets) == pytest.approx(0.375)


# ---------------------------------------------------------------- phase 4
def test_burn_rate():
    # error ratio 1.44 % against a 99.9 % SLO: 0.0144 / 0.001 = 14.4
    assert c.burn_rate(0.0144, 0.999) == pytest.approx(14.4)

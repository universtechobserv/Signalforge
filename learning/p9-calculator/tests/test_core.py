import pytest

from p9_calculator.core import calculate, parse_number


def test_parse_number():
    assert parse_number("3.5") == 3.5
    assert parse_number(" 42 ") == 42.0          # spaces around the number are fine


@pytest.mark.parametrize("bad", ["abc", "", "1,000"])
def test_parse_rejects_text(bad):
    with pytest.raises(ValueError, match="(?i)not a number"):
        parse_number(bad)


@pytest.mark.parametrize("a, op, b, want", [(6, "+", 3, 9), (10, "-", 4, 6), (7, "*", 6, 42),
                                            (7, "/", 2, 3.5), (2, "**", 10, 1024)])
def test_calculate(a, op, b, want):
    assert calculate(a, op, b) == want


def test_divide_by_zero():
    with pytest.raises(ValueError, match="(?i)divide by zero"):
        calculate(1, "/", 0)


def test_unknown_operator():
    with pytest.raises(ValueError, match="(?i)unknown operator"):
        calculate(2, "^", 3)

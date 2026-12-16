from fractions import Fraction

import pytest
from hypothesis import given
from hypothesis import strategies as st

from stet import exact


@pytest.mark.parametrize(
    ("text", "value"),
    [("₹1,200", 1200), ("A) 25 km/hr", 25), ("12.5%", Fraction(25, 2)), ("33 1/3%", Fraction(100, 3)), ("-4", -4), ("2/5", Fraction(2, 5)), ("Rs. 4,50,000", 450000)],
)
def test_reads_printed_options(text, value):
    assert exact.read_value(text) == value


def test_words_are_not_numbers():
    assert exact.read_value("None of these") is None
    assert exact.read_value("Only P and Q") is None


def test_the_same_value_in_different_clothes():
    assert exact.same(exact.read_value("1/2"), exact.read_value("0.5"))
    assert exact.same(exact.read_value("7 : 3"), exact.read_value("14 : 6"))
    assert exact.same(exact.sqrt(48), 4 * exact.sqrt(3))
    assert not exact.same(exact.sqrt(2), Fraction(1414, 1000))


@given(st.fractions(max_denominator=500), st.fractions(max_denominator=500).filter(bool))
def test_division_never_leaks_a_float(a, b):
    assert not isinstance(exact.div(a, b), float)
    assert exact.same(exact.div(a, b) * b, a)


@given(st.integers(-(10**9), 10**9))
def test_indian_commas_read_back(n):
    assert exact.read_value(exact.group_indian(n)) == n


def test_logs_are_exact_when_they_can_be():
    assert exact.log(8, 2) == 3
    assert exact.log(Fraction(1, 9), 3) == -2
    assert exact.log(8, 4) == Fraction(3, 2)

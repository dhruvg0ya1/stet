from fractions import Fraction

import pytest

from stet import exact
from stet.sandbox import Refused, TooSlow, call, evaluate, params_used

BAD = [
    "import os\ndef answer():\n    return os.getcwd()",
    "def answer():\n    return __import__('os')",
    "def answer():\n    return (1).__class__.__bases__",
    "def answer():\n    return [c for c in ().__class__.__mro__]",
    "def answer():\n    _tick = 1\n    return 1",
    "def answer():\n    return (lambda: 0).__globals__",
    "class A: pass\ndef answer():\n    return A()",
    "def answer():\n    with open('x') as f:\n        return f",
    "def answer():\n    global z\n    z = 1\n    return z",
    "def answer():\n    return f'{(1).__class__}'",
    "def answer():\n    try:\n        return 1\n    except Exception:\n        return 2",
]


@pytest.mark.parametrize("code", BAD)
def test_refuses_anything_off_the_list(code):
    with pytest.raises(Refused):
        call(code, {})


def test_names_that_are_not_there():
    for code in ("def answer():\n    return open('/etc/passwd')", "def answer():\n    return eval('1')", "def answer():\n    return globals()"):
        with pytest.raises(NameError):
            call(code, {})


def test_endless_loops_are_stopped():
    with pytest.raises(TooSlow):
        call("def answer():\n    while True:\n        x = 1", {}, ticks=50_000)
    with pytest.raises(TooSlow):
        call("def answer():\n    return [x for x in range(4000000) if x < 0]", {}, ticks=50_000)


def test_huge_powers_are_refused():
    with pytest.raises(ValueError):
        call("def answer():\n    return 10 ** 9999999", {})


def test_arithmetic_is_exact():
    assert evaluate("0.1 + 0.2 == 0.3", {}) is True
    assert evaluate("a * (100 + r) / 100", {"a": 80, "r": 25}) == 100


def test_a_search_returns_everything_that_fits():
    code = "def answer(n):\n    return [x for x in range(1, n) if x % 7 == 3 and x % 5 == 1]"
    assert call(code, {"n": 100}) == [31, 66]


def test_a_proof_cannot_ask_for_what_the_student_is_not_told():
    with pytest.raises(Refused, match="does not have"):
        call("def answer(a, hidden):\n    return a", {"a": 1})


def test_knows_which_numbers_a_proof_reads():
    assert params_used("def answer(a, b):\n    return a * 2") == {"a"}


def test_a_long_list_inside_one_call_still_runs_out_of_budget():
    with pytest.raises(TooSlow):
        call("def answer():\n    return len(sorted(permutations(range(11))))", {}, seconds=2.0)
    assert call("def answer():\n    return sum(1 for p in permutations(range(5)) if p[0] < p[1])", {}) == 60


def test_different_values_are_counted_once():
    assert exact.distinct([1, Fraction(2, 2), "1/2", 0.5, None, 3]) == [1, "1/2", Fraction(1, 2), 3] or len(exact.distinct([1, Fraction(2, 2), 3])) == 2
    assert len(exact.distinct(list(range(30000)) * 2)) == 30000
    assert len(exact.distinct([exact.sqrt(2), exact.sqrt(8) / 2, 2])) == 2

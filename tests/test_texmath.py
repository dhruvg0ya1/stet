import pytest

from stet.texmath import lines


@pytest.mark.parametrize(
    ("tex", "env", "want"),
    [
        (r"100 \times \frac{100+25}{100} = 125", {}, [True]),
        (r"1.2x - 20 = 0.5x + 1 \implies 0.7x = 21", {"x": 30}, [True, True]),
        (r"\sqrt{48} = 4\sqrt{3}", {}, [True]),
        (r"\log_{2} 8 + \log_{3}{9} = 5", {}, [True]),
        (r"12{,}500 \times 4 = 50{,}000", {}, [True]),
        (r"x^2 - 5x + 6 = 0", {"x": 3}, [True]),
        (r"\binom{10}{2} = 45", {}, [True]),
        (r"40 = 8 \times 6", {}, [False]),
        (r"2(a+b) \le 25", {"a": 4, "b": 9}, [False]),
        (r"\text{profit} = 20", {}, [None]),
        (r"y = 4", {}, [None]),
    ],
)
def test_tests_a_line_as_printed(tex, env, want):
    assert [x.holds for x in lines(tex, env)] == want


def test_a_line_it_cannot_read_is_never_called_true():
    assert all(x.holds is None for x in lines(r"\overline{AB} \parallel \overline{CD} = \mathfrak{z}", {}))

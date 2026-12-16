"""The loop around the model, tried with a model that reads from a script."""

from stet.checks import CLUMSY, Mark, _plain
from stet.desk import Brief, Draft, Outcome, settle, tempting
from stet.llm import Reply


class Script:
    """Always ranks the options that contain a given word first."""

    name = "script"

    def __init__(self, likes: str):
        self.likes, self.asked = likes, 0

    def ask(self, prompt, schema, system=""):
        self.asked += 1
        rows = [x.strip() for x in prompt.splitlines() if x.startswith("   ")]
        order = sorted(sorted(rows, key=lambda r: r[3:], reverse=True), key=lambda r: self.likes not in r)
        return Reply({"answers": [{"number": 1, "first": order[0][0], "second": order[1][0], "third": order[2][0]}]}, "script")


def test_the_options_a_stranger_likes_are_kept():
    wrong = [{"text": f"blunt claim {i}"} for i in range(3)] + [{"text": f"a careful claim {i}"} for i in range(3)]
    d = {"questions": [{"stem": "What follows?", "right": {"text": "a careful truth"}, "right_again": "the truth, said flatly", "wrong": wrong}]}
    m = Script("careful")
    got = tempting(d, m, lambda r: None)
    assert got[0]["wrong"] == [3, 4, 5]
    assert got[0]["right"] == 1, "the wording the guesser likes less is the one to print"
    assert m.asked == 6


def test_the_best_attempt_wins_not_the_last():
    def draft(verdict, rated):
        return Draft({"evidence": {"level": {"rated": rated}}}, [Mark("key", "pass", "")], {"verdict": verdict})

    o = Outcome(Brief("x", "t", "s", 3))
    o.attempts = [draft("stands", 2), draft("stands", 3), draft("struck", 3)]
    assert o.final is o.attempts[1]
    o.attempts = [draft("struck", 3), draft("waits", 1)]
    assert o.final is o.attempts[1]


def test_a_split_goes_to_the_harder_level():
    assert settle([2, 3])["rated"] == 3 and settle([1, 2, 2])["rated"] == 2 and settle([]) == {}


def test_lines_nobody_would_write_by_hand():
    for bad in (r"\frac{5}{5}k", "x + -1", "y = 1x + 4", r"\frac{7}{1}"):
        assert CLUMSY.search(bad), bad
    for fine in (r"\frac{1}{x}", r"\frac{5}{6}", "11x", "x - 1", "2^1", "x = 1", r"\frac{15}{5}"):
        assert not CLUMSY.search(fine), fine
    assert _plain(r"\frac{5}{5}") == "5/5"

"""The loop around the model, tried with a model that reads from a script."""

from stet.checks import CLUMSY, Mark, _plain, maths_single
from stet.desk import Brief, Draft, Outcome, code, second_proof, settle, tempting, you_form
from stet.llm import Reply
from stet.sandbox import call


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


def test_a_second_program_finds_what_the_print_leaves_out():
    q = {
        "id": "x", "section": "QA", "format": "mcq", "stem": "A number from 1 to [[n]] leaves remainder [[r]] when divided by 7. What is it?", "params": {"n": 10, "r": 2}, "let": [], "answer": "9", "key": "A",
        "options": [{"text": "[[answer]]", "expr": "answer"}, {"text": "[[r]]", "expr": "r", "slip": "stop at the first one"}],
        "proof": "def answer(n, r):\n    return [k for k in range(3, n + 1) if k % 7 == r]",
    }  # fmt: skip

    class Literal:
        name = "literal"

        def ask(self, prompt, schema, system=""):
            assert "from 1 to 10" in prompt and "[[" not in prompt
            return Reply({"proof": "def answer():\n    return [k for k in range(1, 11) if k % 7 == 2]", "open": "two numbers fit"}, "literal")

    two = second_proof(q, Literal())
    assert two["count"] == 2 and two["agrees"]
    q["evidence"] = {"second_proof": two}
    m = maths_single(q, [9])
    assert m.status == "query" and "also allows 2" in m.note
    q["evidence"]["second_proof"] = {**two, "found": ["9"], "count": 1}
    assert maths_single(q, [9]).status == "pass"
    q["evidence"]["second_proof"] = {"proof": "", "problem": "it crashed"}
    assert maths_single(q, [9]).status == "pass", "a program that does not run says nothing about the question"


def test_harmless_imports_are_dropped_and_their_nicknames_kept():
    src = code("from fractions import Fraction as F, Fraction\nimport math as m\nimport itertools\ndef answer():\n    assert F(1, 2) == Fraction(1, 2)\n    return F(m.floor(F(7, 2)), 2) + len(list(itertools.permutations([1, 2])))")
    assert "import" not in src
    assert call(src, {}) == call("def answer():\n    return Fraction(7, 2)", {})


def test_a_slip_reads_after_if_you():
    assert you_form("finds the ratio 8 : 13 and stops there, without checking") == "find the ratio 8 : 13 and stop there, without checking"
    assert you_form("makes one count whole but forgets to check the other") == "make one count whole but forget to check the other"
    assert you_form("add the costs and taxes") == "add the costs and taxes"
    assert you_form("assume BE and CF are medians") == "assume BE and CF are medians"

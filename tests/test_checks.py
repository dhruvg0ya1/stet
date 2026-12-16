import copy

from stet.checks import check_maths, verdict
from stet.clones import Bank, behaviour, is_repeat, overlap, shingles
from stet.question import printed


def box(marks, name):
    return next(m for m in marks if m.box == name)


def test_a_good_question_has_no_marks_against_it(election):
    marks = check_maths(election)
    assert not [m for m in marks if m.status in ("fail", "query")]
    assert "2500" in box(marks, "key").note


def test_nothing_goes_out_unread(election):
    assert verdict(check_maths(election))["verdict"] == "waits"  # no second reader yet
    election["evidence"] = {"readers": [{"model": "a", "answer": "2500", "agrees": True}]}
    assert verdict(check_maths(election))["verdict"] == "stands"


def test_wrong_key(election):
    i = next(i for i, o in enumerate(election["options"]) if o["expr"] != "answer")
    election["key"], election["answer"] = "ABCD"[i], election["options"][i]["expr"]
    m = box(check_maths(election), "key")
    assert m.status == "fail" and "The proof gets 2500" in m.note


def test_two_right_options(election):
    i = next(i for i, o in enumerate(election["options"]) if o["expr"] != "answer")
    election["options"][i] = {"text": "5000/2", "expr": "answer", "slip": "x"}
    assert box(check_maths(election), "single").status == "fail"


def test_a_proof_that_copies_the_key_proves_nothing(election):
    election["proof"] = "def answer(a, v, w, m):\n    return 2500"
    m = box(check_maths(election), "key")
    assert m.status == "fail" and "whatever the numbers" in m.note


def test_two_answers_fit(election):
    election["proof"] = election["proof"].replace("return fits", "return fits + [17]")
    marks = check_maths(election)
    assert box(marks, "single").status == "fail"


def test_a_false_line_in_the_working(election):
    election["solution"]["steps"][3]["tex"] = r"\frac{[[lead]]}{100}N = [[m - v + 5]]"
    m = box(check_maths(election), "working")
    assert m.status == "fail" and "Step 4" in m.note


def test_a_number_typed_into_the_stem_is_noticed(election):
    election["stem"] = election["stem"].replace("[[m]]", "350")
    assert box(check_maths(election), "wording").status == "query"


def test_the_question_prints_with_every_blank_filled(election):
    p = printed(election)
    assert "[[" not in str(p["stem"]) + str(p["options"]) + str(p["solution"])


TRADER = {"id": "t", "section": "QA", "stem": "A trader marks goods [[m]]% above cost and gives a discount of [[d]]%. What is his profit per cent?", "params": {"m": 40, "d": 25}, "let": [["s", "(100 + m) * (100 - d) / 100"]], "answer": "s - 100"}
TOWN = {"id": "p", "section": "QA", "stem": "A town's population rises by [[x]]% one year and falls by [[y]]% the next. Find the net change per cent.", "params": {"y": 10, "x": 20}, "let": [["k", "(1 + x/100) * (1 - y/100)"]], "answer": "(k - 1) * 100"}


def test_the_same_sum_in_another_story_is_a_repeat():
    assert overlap(shingles(TRADER["stem"]), shingles(TOWN["stem"])) < 0.05
    assert behaviour(TRADER) & behaviour(TOWN)
    top = Bank([Bank.entry(TRADER)]).nearest(Bank.entry(TOWN))[0]
    assert top.layer == "behaviour" and is_repeat(top)


def test_a_different_question_on_the_same_story_is_not():
    other = copy.deepcopy(TRADER)
    other.update(id="o", answer="100 * m / (100 + m) + 0 * d", let=[])
    assert not behaviour(TRADER) & behaviour(other)

import itertools

import pytest

from stet.puzzle import Puzzle, follows, judge, worth


def brute(spec):
    names = list(spec["vars"])
    found = []
    for seats in itertools.permutations(range(1, 7)):
        w = dict(zip(names, seats, strict=True))
        if all(eval(r["expr"], {"abs": abs, "gap": abs(w["P"] - w["Q"])}, w) for r in spec["rules"]):
            found.append(w)
    return found


def test_finds_every_arrangement_and_no_other(row_puzzle):
    got = Puzzle(row_puzzle).solve().worlds
    want = brute(row_puzzle)
    assert sorted(map(str, got)) == sorted(map(str, want))


@pytest.mark.parametrize("drop", range(5))
def test_still_right_when_a_clue_is_missing(row_puzzle, drop):
    row_puzzle["rules"].pop(drop)
    assert Puzzle(row_puzzle).solve().count == len(brute(row_puzzle))


def test_must_means_every_arrangement(row_puzzle):
    p = Puzzle(row_puzzle)
    q = {"ask": {"kind": "must"}, "options": [{"text": "", "expr": e} for e in ("P == 2", "T == 5", "S > U", "U == 6")]}
    r = judge(p, q)
    assert r["right"] == [0]
    assert r["options"][1]["case"]["T"] != 5  # and it can show the arrangement that breaks a wrong option


def test_a_question_the_clues_do_not_settle(row_puzzle):
    r = judge(Puzzle(row_puzzle), {"ask": {"kind": "value", "expr": "T"}, "options": [{"text": "5", "expr": "5"}, {"text": "6", "expr": "6"}]})
    assert r["right"] == [] and set(r["values"]) == {"5", "6"}


def test_who_is_in_a_seat(row_puzzle):
    r = judge(Puzzle(row_puzzle), {"ask": {"kind": "value", "expr": "who(4)"}, "options": [{"text": "P", "expr": "'P'"}, {"text": "Q", "expr": "'Q'"}]})
    assert r["right"] == [1]


def test_a_deduction_stands_only_on_the_clues_it_quotes(row_puzzle):
    p = Puzzle(row_puzzle)
    assert follows(p, "P in (2, 6)", [1, 5], []) is None
    broken = follows(p, "P == 2", [1, 5], [])
    assert broken is not None and broken["P"] == 6


def test_every_clue_is_worth_something(row_puzzle):
    assert all(w["without"] > 2 for w in worth(Puzzle(row_puzzle)))


def test_clashing_clues_leave_nothing(row_puzzle):
    row_puzzle["rules"].append({"text": "", "expr": "Q != 4"})
    assert Puzzle(row_puzzle).solve().count == 0

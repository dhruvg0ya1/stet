"""The open models' answers: which ones are kept, and which questions are asked again."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals"))
from common import stamp  # noqa: E402
from gather import merge  # noqa: E402
from open_panel import settled, verdict  # noqa: E402

ITEM = {"id": "q1", "text": "What is 2 + 2?", "options": [], "key": "4"}


def row(**more):
    return {"id": "q1", "q": stamp(ITEM), "limit": 6000, "model": "m", "try": 0, "answer": "4", "right": True, "stopped": "stop", **more}


def test_an_answer_to_the_old_wording_is_dropped():
    assert merge([row(q="an-older-one")], [ITEM]) == []


def test_a_finished_answer_beats_one_that_was_cut_off_whichever_came_first():
    cut, done = row(answer="", right=False, stopped="length", limit=24000), row()
    assert merge([cut, done], [ITEM]) == merge([done, cut], [ITEM]) == [done]


def test_an_error_never_replaces_an_answer():
    assert merge([row(), row(answer="", right=False, error="TimeoutError", stopped=None)], [ITEM]) == [row()]


def test_only_unfinished_answers_are_asked_again_and_only_with_more_room():
    cut = row(answer="", right=False, stopped="length")
    assert settled(row(), 24000)
    assert settled(cut, 6000) and not settled(cut, 24000)
    assert not settled(row(error="TimeoutError"), 6000)


def test_the_last_answer_line_is_the_one_that_counts():
    assert verdict("ANSWER: 5\nwait, no\nANSWER: **4**", ITEM) == ("4", True)
    assert verdict("It is four.", ITEM) == ("", False)

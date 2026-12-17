"""Which level gets printed, and what the page says about it."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "evals")]
from settle_levels import settle  # noqa: E402

from stet.checks import level_mark  # noqa: E402

YES, NO = True, False


def test_it_takes_two_opinions_to_move_a_level():
    assert settle(3, 2, [YES, YES, YES, YES]) == 2
    assert settle(3, 2, [YES, NO, NO, YES]) == 3  # readers say easier, small models do not
    assert settle(3, 3, [YES, YES, YES, YES]) == 3  # small models find it easy, readers do not
    assert settle(2, 3, [NO, NO, NO, YES]) == 3


def test_it_moves_one_step_at_a_time_and_never_on_thin_evidence():
    assert settle(3, 1, [YES] * 4) == 2
    assert settle(3, 1, [YES, YES]) == 3
    assert settle(3, None, [YES] * 4) == 3


def level(asked, **lv):
    return level_mark({"lod": asked, "evidence": {"level": lv}})


def test_the_mark_says_why_a_level_was_moved():
    m = level(3, rated=2, ratings=[2, 2], final=2, small_models={"right": 4, "of": 4})
    assert m.status == "pass" and "printed as level 2" in m.note and "4 times in 4" in m.note
    assert level(3, rated=1, ratings=[1, 1], final=2, small_models={"right": 4, "of": 4}).status == "query"


def test_the_mark_says_when_the_small_models_do_not_settle_it():
    m = level(3, rated=2, ratings=[2, 2], final=3, small_models={"right": 2, "of": 4})
    assert m.status == "query" and "so the level stays" in m.note
    assert "Small models" not in level(3, rated=2, ratings=[2, 2], final=3, small_models={"right": 1, "of": 1}).note

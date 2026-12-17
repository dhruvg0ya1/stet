from dataclasses import replace

import pytest

from stet.shelf import Shelf, load, rrf, try_card

CARDS = load()


@pytest.mark.parametrize("card", [c for c in CARDS if c.test], ids=lambda c: c.id)
def test_every_formula_on_the_shelf_holds(card):
    assert try_card(card) is None


def test_most_of_the_shelf_is_testable():
    assert len(CARDS) >= 100
    assert sum(1 for c in CARDS if c.test) >= 0.75 * len(CARDS)


def test_word_search_finds_the_obvious_card():
    ids = [c.id for c in Shelf(CARDS).find("the same mixture is drawn off and replaced with water several times", how="words")]
    assert "mix-replace" in ids


def test_fusion_rewards_agreement():
    assert rrf([[1, 2, 3], [2, 3, 1]])[0] == 2


def test_other_names_find_the_card_when_the_student_has_forgotten_the_real_one():
    ask = "how many factors does 1800 have? I keep missing some when I list them out"
    assert "num-divisor-count" in [c.id for c in Shelf(CARDS).find(ask, how="words")]
    assert "num-divisor-count" not in [c.id for c in Shelf([replace(c, also=()) for c in CARDS]).find(ask, how="words")]


def test_every_card_has_other_names_and_the_writer_is_not_shown_them():
    assert all(3 <= len(c.also) <= 8 for c in CARDS)
    assert not [c.id for c in CARDS if "; ".join(c.also) in c.brief()]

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

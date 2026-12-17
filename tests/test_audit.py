"""The audit, with two models that read from a script."""

from stet.audit import judge, load, mark
from stet.llm import Reply

ITEM = {"id": "1", "question": "What is 2 + 3?", "options": ["A) 4", "B) 5", "C) 6"], "key": "C"}


class Solver:
    def __init__(self, option, state="sound"):
        self.name, self.option, self.state = f"says-{option}", option, state

    def ask(self, prompt, schema, system=""):
        assert "key" not in prompt.split("OPTIONS")[1].split("- ")[0].lower(), "the printed key must not be shown"
        return Reply({"answer": "5", "option": self.option, "also": "", "state": self.state, "why": "2 + 3 is 5.", "proof": "def answer():\n    return 2 + 3"}, self.name)


def test_both_against_the_key_is_a_fault():
    r = mark(ITEM, [Solver("B"), Solver("B")])
    assert r["verdict"] == "faulty"
    assert r["reads"][0]["proof"] == {"value": "5", "options": ["B"], "found": 1}


def test_a_disagreement_goes_to_a_person():
    assert mark(ITEM, [Solver("B"), Solver("C")])["verdict"] == "look"
    assert judge(ITEM, [{"error": "timed out"}, {"option": "C", "state": "sound"}]) == "look"


def test_a_sound_question_passes():
    assert mark({**ITEM, "key": "B"}, [Solver("B"), Solver("B")])["verdict"] == "sound"
    assert mark({**ITEM, "key": "B"}, [Solver("B", "more than one fits"), Solver("B", "more than one fits")])["verdict"] == "faulty"


def test_it_reads_a_spreadsheet(tmp_path):
    f = tmp_path / "bank.csv"
    f.write_text("Question,A,B,C,D,Key\n\"What is 2 + 3?\",4,5,6,7,(b)\n", encoding="utf-8-sig")
    got = load(f)
    assert got == [{"id": "1", "question": "What is 2 + 3?", "options": ["A) 4", "B) 5", "C) 6", "D) 7"], "key": "B"}]

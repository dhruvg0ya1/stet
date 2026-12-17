"""The bank has to keep earning its place: every question is marked again on every push."""

import json
import os
import subprocess
import sys
from functools import cache
from pathlib import Path

import jsonschema
import pytest

from stet.browser import sibling
from stet.checks import check_maths, check_puzzle, verdict
from stet.desk import question_text
from stet.puzzle import Puzzle
from stet.question import printed

ROOT = Path(__file__).resolve().parents[1]
QA = json.loads((ROOT / "bank/qa.json").read_text(encoding="utf-8"))
SETS = json.loads((ROOT / "bank/dilr.json").read_text(encoding="utf-8"))
READING = json.loads((ROOT / "bank/varc.json").read_text(encoding="utf-8"))
SCHEMA = json.loads((ROOT / "schema/question.schema.json").read_text(encoding="utf-8"))


@cache
def marks_of(qid):
    """Some proofs take seconds, so each question is marked once and every test reads the same marks."""
    return check_maths(next(q for q in QA if q["id"] == qid))


@pytest.mark.parametrize("q", QA, ids=lambda q: q["id"])
def test_quant(q):
    jsonschema.validate(q, SCHEMA)
    marks = marks_of(q["id"])
    assert not [m.note for m in marks if m.status == "fail"]
    text = json.dumps(printed(q), ensure_ascii=False)
    assert "[[" not in json.dumps([printed(q)[k] for k in ("stem", "solution")]) and "—" not in text


@pytest.mark.parametrize("s", SETS, ids=lambda s: s["id"])
def test_logic_set(s):
    assert 1 <= Puzzle(s["world"]).solve().count <= 12
    for row in check_puzzle(s):
        assert not [m.note for m in row if m.status == "fail"]
    assert s["translation"]["same"] is True, "two translators should read the clues the same way"
    assert "None of" not in question_text(s)


@pytest.mark.parametrize("s", READING, ids=lambda s: s["id"])
def test_passages_are_the_authors_own_words(s):
    source = next(x for x in json.loads((ROOT / "bank/sources.json").read_text(encoding="utf-8")) if x["id"] == s["id"])
    book = " ".join(source["paragraphs"])
    assert all(x in book for x in s["sentences"])
    assert s["source"]["licence"].startswith("CC BY")


def test_there_are_enough_of_them():
    total = len(QA) + sum(len(s["questions"]) for s in SETS) + sum(len(s["questions"]) for s in READING)
    assert total >= 60


def test_fresh_numbers_make_a_proved_question():
    q = next(q for q in QA if q["id"] == "qa-11")
    r = json.loads(sibling(json.dumps(q), seed=4))
    assert r["question"]["params"] != q["params"]
    assert r["marks"][0]["status"] == "pass"


def test_the_verdict_in_the_file_is_the_verdict_today():
    for q in QA:
        fails = [m for m in marks_of(q["id"]) if m.status == "fail"]
        assert (q["verdict"] == "struck") == bool(fails)
        assert verdict(marks_of(q["id"]))["verdict"] in ("stands", "waits")


def test_the_bank_comes_out_of_the_tapes():
    """Every question is put together again from the reply the writer gave, with no key and no network."""
    out = subprocess.run([sys.executable, str(ROOT / "scripts/replay.py")], capture_output=True, text=True, env={**os.environ, "PYTHONPATH": f"{ROOT}/src:{ROOT}/scripts"})
    assert out.returncode == 0, out.stdout + out.stderr

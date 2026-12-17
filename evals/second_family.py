"""Two jobs for a model from another lab, both on free runners.

  missing   the questions with a needed phrase cut out, and the same questions whole. Does it notice, and does it cry wolf?
  guess     the reading questions without their passage. Can it guess the key?
  first     the same for the first batch of reading questions, so there is a before and an after

    python evals/second_family.py make [missing|guess|first]     writes evals/results/second-family-items.json
    gh workflow run open-panel.yml -f items=evals/results/second-family-items.json -f tag=second-family -f models='[...]'
    python evals/second_family.py score    reads what came back
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections import defaultdict

from common import BANK, RESULTS, ROOT, read, save, share

from stet.desk import as_exam, rc_question

ITEMS = RESULTS / "second-family-items.json"
FIRST = "2aad9b1"  # the commit that still holds the first batch of reading questions
MISSING = """You check exam questions before they are printed. Here is one.

{question}

Read it as a careful student would. Is there a fact it needs and does not give, so that two students could fairly reach two different answers? Do not suggest improvements. Most questions are complete, and you should say so when they are.

Think it through briefly. Finish with one line in exactly one of these forms:
ANSWER: complete
ANSWER: missing, and then what is missing in a few words"""
GUESS = """This question came from a reading passage, but the passage has been lost. Pick the option most likely to be right, using only the wording of the question and the options and what you know of the world.

{question}

Do not explain. Finish with one line in exactly this form:
ANSWER: <letter>"""


def make(which: str = "") -> None:
    altered = {r["id"]: r for r in read(RESULTS / "altered.json")}
    out = []
    for q in read(BANK / "qa.json"):
        if q["id"] in altered:
            out.append({"id": f"missing/cut/{q['id']}", "ask": MISSING.format(question=altered[q["id"]]["loosened"]["stem"]), "key": "missing", "options": [], "text": ""})
            out.append({"id": f"missing/whole/{q['id']}", "ask": MISSING.format(question=as_exam(q)), "key": "complete", "options": [], "text": ""})
    first = json.loads(subprocess.run(["git", "show", f"{FIRST}:bank/varc.json"], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    for kind, sets in (("guess", read(BANK / "varc.json")), ("first", first)):
        for s in sets:
            for n, q in enumerate(s["questions"], 1):
                out += [{"id": f"{kind}/{k}/{q['id']}", "ask": GUESS.format(question=rc_question(q, n)) + f"\n(Sheet {k})", "key": q["key"], "options": [], "text": ""} for k in range(1, 6)]
    out = [x for x in out if x["id"].startswith(which)]
    save(ITEMS, out)
    print(len(out), "items")


def score() -> None:
    rows = read(RESULTS / "open-panel-second-family.json")
    ours = {r["id"]: r["caught"] for r in read(RESULTS / "faults-rows.json") if r["fault"] == "loosened"}
    out = {}
    for m in sorted({r["model"] for r in rows}):
        mine = [r for r in rows if r["model"] == m and r["answer"] and not r.get("error")]
        cut = {r["id"].split("/")[2]: r["right"] for r in mine if r["id"].startswith("missing/cut")}
        whole = {r["id"].split("/")[2]: r["answer"].lower().startswith("missing") for r in mine if r["id"].startswith("missing/whole")}
        both = [i for i in cut if i in ours]
        by: dict[str, list[bool]] = defaultdict(list)
        for r in mine:
            if r["id"].startswith("guess/"):
                by[r["id"].split("/")[2]].append(r["right"])
        before = [r["right"] for r in mine if r["id"].startswith("first/")]
        out[m] = {
            "caught": share(sum(cut.values()), len(cut)), "cried_wolf": share(sum(whole.values()), len(whole)),
            "ours": share(sum(ours[i] for i in both), len(both)), "either": share(sum(ours[i] or cut[i] for i in both), len(both)),
            "guess": {"right": sum(map(sum, by.values())), "of": sum(map(len, by.values())), "always": sum(all(v) for v in by.values()), "questions": len(by)},
            "guess_first": {"right": sum(before), "of": len(before)},
        }  # fmt: skip
        print(m, out[m])
    save(RESULTS / "second-family.json", out)


if __name__ == "__main__":
    {"make": make, "score": score}[sys.argv[1]](*sys.argv[2:])

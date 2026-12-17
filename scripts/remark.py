"""Marks the whole bank again with the checks as they are now. No model is asked anything.

python scripts/remark.py
"""

import time
from pathlib import Path

from build_bank import read, save

from stet.checks import check_maths, check_puzzle, check_reading, check_verbal, verdict
from stet.clones import Bank, Entry, shingles
from stet.desk import settle

ROOT = Path(__file__).resolve().parents[1] / "bank"


def main() -> None:
    qa, dilr, rc, va = (read(ROOT / f) for f in ("qa.json", "dilr.json", "varc.json", "verbal.json"))
    book = {s["id"]: "\n\n".join(s["paragraphs"]) for s in read(ROOT / "sources.json")}
    vectors = read(ROOT / "vectors.json") or {}
    entries = [Bank.entry(q, vectors.get(q["id"])) for q in qa]
    for s in dilr:
        entries += [Entry(q["id"], q["stem"], shingles(s["setup"] + " " + q["stem"])) for q in s["questions"]]
    for s in rc:
        entries += [Entry(q["id"], q["stem"], shingles(" ".join(o["text"] for o in q["options"]) + " " + q["stem"])) for q in s["questions"]]
    bank = Bank(entries)

    for q in [*qa, *[q for s in [*dilr, *rc] for q in s["questions"]], *va]:
        rated = (q.get("evidence") or {}).get("level") or {}
        if rated.get("ratings"):
            q["evidence"]["level"] = {**rated, **settle(rated["ratings"])}

    took: dict[str, float] = {}

    def put(q: dict, marks: list) -> None:
        q.update(marks=[m.dict() for m in marks], **verdict(marks))

    for q in qa:
        began = time.perf_counter()
        put(q, check_maths(q, bank, vectors.get(q["id"])))
        took[q["id"]] = round(time.perf_counter() - began, 3)
    save(ROOT.parent / "evals" / "results" / "check-times.json", [{"id": k, "s": v} for k, v in took.items()])
    for s in dilr:
        for q, row in zip(s["questions"], check_puzzle(s, bank), strict=True):
            put(q, row)
    for s in rc:
        for q, row in zip(s["questions"], check_reading(s, bank), strict=True):
            put(q, row)
    for q in va:
        put(q, check_verbal(q, book["va-a" if q["id"].startswith("va-01") else "va-b"], Bank([e for e in entries if not e.id.startswith("va")])))
    for name, rows in (("qa.json", qa), ("dilr.json", dilr), ("varc.json", rc), ("verbal.json", va)):
        save(ROOT / name, rows)
    every = [*qa, *[q for s in dilr for q in s["questions"]], *[q for s in rc for q in s["questions"]], *va]
    for v in ("stands", "waits", "struck"):
        print(v, sum(q["verdict"] == v for q in every), [q["id"] for q in every if q["verdict"] == v and v != "stands"])


if __name__ == "__main__":
    main()

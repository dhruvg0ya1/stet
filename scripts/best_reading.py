"""Puts together the hardest set from two batches of reading questions, then has it guessed afresh.

    python scripts/best_reading.py OLD.json [--live]

For each place on a passage the question that strangers guessed less often stays. The guesses that chose it are not reported: the
finished set is read and guessed again, so the figures belong to the set as it stands.
"""

import argparse
import copy
import json
from pathlib import Path

from build_bank import read, save

from stet.checks import check_reading, verdict
from stet.clones import Bank
from stet.desk import Brief, Outcome, leak, read_passage
from stet.llm import Tape, connect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "bank" / "varc.json"
RANK = {"stands": 1, "waits": 1, "struck": 0}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("old")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--guesser", default="claude-sonnet-5-5")
    a = ap.parse_args()
    readers = [Tape(ROOT / "runs" / f"rc-{n}.jsonl", connect(f"claude-cli:{n}") if a.live else None, name=n) for n in ("claude-haiku-5-5", "claude-sonnet-5-5")]
    guesser = next(r for r in readers if r.name == a.guesser)
    old = {s["id"]: s for s in json.loads(Path(a.old).read_text(encoding="utf-8"))}
    sets = read(OUT)
    for item in sets:
        picked = []
        for was, now in zip(old[item["id"]]["questions"], item["questions"], strict=True):
            better = min((now, was), key=lambda q: (-RANK[q["verdict"]], leak(q)))
            picked.append(copy.deepcopy(better))
            print(item["id"], now["id"], "kept", "new" if better is now else "old", f"old {leak(was):.2f} new {leak(now):.2f}", better["kind"])
        item["questions"] = picked
        o = Outcome(Brief(item["id"], item["topic"], item["title"], item["lod"]))
        for q in picked:
            q.pop("cut", None)
        read_passage(item, readers, guesser, o.spend)
        for q, row in zip(item["questions"], check_reading(item, Bank()), strict=True):
            q.update(marks=[m.dict() for m in row], **verdict(row))
        item["made"]["usd"] = round(item["made"]["usd"] + old[item["id"]]["made"]["usd"], 4)
        print("   now", [round(leak(q), 2) for q in item["questions"]], [q["verdict"] for q in item["questions"]])
    save(OUT, sets)


if __name__ == "__main__":
    main()

"""Puts finished logic sets in front of the blind readers again, without rewriting them.

python scripts/reread_sets.py [--live]
"""

import argparse
from pathlib import Path

from build_bank import read, save

from stet.checks import check_puzzle, verdict
from stet.clones import Bank
from stet.desk import Brief, Outcome, read_set, translate_again
from stet.llm import Tape, connect
from stet.puzzle import Puzzle, worth

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "bank" / "dilr.json"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    readers = [Tape(ROOT / "runs" / f"dilr-{n}.jsonl", connect(f"claude-cli:{n}") if a.live else None, name=n) for n in ("claude-haiku-5-5", "claude-sonnet-5-5")]
    sets = read(OUT)
    for item in sets:
        item.pop("unread", None)
        o = Outcome(Brief(item["id"], item["topic"], item["skill"], item["lod"]))
        item["doubts"] = read_set(item, readers, o.spend)
        item["translation"] = translate_again(item, readers[-1], o.spend)
        puzzle = Puzzle(item["world"])
        item["arrangements"] = puzzle.solve().count
        item["clue_worth"] = worth(puzzle, limit=2000)
        for q, row in zip(item["questions"], check_puzzle(item, Bank()), strict=True):
            q.update(marks=[m.dict() for m in row], **verdict(row))
        print(item["id"], [(q["verdict"], [r["agrees"] for r in q["evidence"]["readers"]]) for q in item["questions"]], "same clues:", item["translation"].get("same"), item["translation"].get("problem", ""), item.get("unread", ""), f"${o.usage['usd']:.2f}", flush=True)
    save(OUT, sets)


if __name__ == "__main__":
    main()

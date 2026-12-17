"""Puts the answers from every runner into one results file.

Runs can overlap, and a question can be reworded while one is still going. So an answer is kept only if it was given to the wording that
is in the bank now, and when two runs answered the same one, the finished answer beats the one that was cut off.

    python evals/gather.py parts --tag bank
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from common import RESULTS, ROOT, exam_items, read, save, stamp


def rank(r: dict[str, Any]) -> tuple[bool, bool, int]:
    """Higher is the better answer to keep: no error, then not cut off, then the one that had more room."""
    return not r.get("error"), r.get("stopped") != "length", r.get("limit", 0)


def merge(rows: list[dict[str, Any]], items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    now = {x["id"]: stamp(x) for x in items}
    best: dict[tuple[str, str, int], dict[str, Any]] = {}
    for r in rows:
        if now.get(r["id"]) != r.get("q"):
            continue
        key = (r["model"], r["id"], r["try"])
        if key not in best or rank(r) >= rank(best[key]):
            best[key] = r
    return [best[k] for k in sorted(best)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("parts", nargs="+", help="folders with the runners' files")
    ap.add_argument("--tag", default="bank")
    ap.add_argument("--items", default="", help="a JSON file of items instead of the bank")
    a = ap.parse_args()
    out = RESULTS / f"open-panel-{a.tag}.json"
    new = [r for d in a.parts for f in sorted(Path(d).rglob("*.json")) for r in read(f)]
    rows = merge([*read(out), *new], read(ROOT / a.items) if a.items else exam_items())
    save(out, rows)
    print(len(new), "answers came in,", len(rows), "kept")


if __name__ == "__main__":
    main()

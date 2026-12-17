"""Decides which level to print on each question.

The level the writer was asked for stands, unless two things that do not know each other both disagree with it on the same side: the
blind readers' rating, and how often small models from other labs get the question right. Then it moves by one. Only finished answers
count here. A small model often runs out of room, and that alone does not make a question hard.

    python scripts/settle_levels.py
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from build_bank import read, save

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evals"))
from common import RESULTS, exam_items, stamp  # noqa: E402
from summary import SMALL  # noqa: E402


def settle(asked: int, rated: int | None, right: list[bool]) -> int:
    if not rated or len(right) < 3:
        return asked
    share = sum(right) / len(right)
    if rated < asked and share >= 0.75:
        return asked - 1
    if rated > asked and share <= 0.25:
        return asked + 1
    return asked


def main() -> None:
    now = {x["id"]: stamp(x) for x in exam_items()}
    sat: dict[str, list[bool]] = defaultdict(list)
    for r in read(RESULTS / "open-panel-bank.json"):
        if r["model"] in SMALL and now.get(r["id"]) == r.get("q") and (r["right"] or (r["answer"] and r.get("stopped") != "length")):
            sat[r["id"]].append(bool(r["right"]))
    moved: list[dict[str, Any]] = []

    def put(q: dict[str, Any]) -> None:
        lv = (q.get("evidence") or {}).get("level") or {}
        if not lv:
            return
        final = settle(q["lod"], lv.get("rated"), sat.get(q["id"], []))
        lv["final"] = final
        lv["small_models"] = {"right": sum(sat[q["id"]]), "of": len(sat[q["id"]])} if sat.get(q["id"]) else None
        if final != q["lod"]:
            moved.append({"id": q["id"], "asked": q["lod"], "rated": lv["rated"], "final": final, **lv["small_models"]})

    for name in ("qa.json", "dilr.json", "varc.json", "verbal.json"):
        rows = read(ROOT / "bank" / name)
        for x in rows:
            for q in x.get("questions") or [x]:
                put(q)
        save(ROOT / "bank" / name, rows)
    save(RESULTS / "levels-moved.json", moved)
    print(len(moved), "moved:", " ".join(f"{m['id']} {m['asked']}->{m['final']}" for m in moved))


if __name__ == "__main__":
    main()

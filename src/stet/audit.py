"""Marks questions that somebody else wrote. All it needs is the printed question, its options and the key.

Two models solve each question without being told the key, and each writes a program that finds the answer again. If both land on
the same thing and it is not the printed key, the question is called faulty. If they disagree, a person should look.
"""

from __future__ import annotations

import csv
import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from stet import exact
from stet.desk import S, code, obj, render
from stet.llm import Model, plain
from stet.question import LABELS
from stet.sandbox import call

AUDIT = obj({"answer": S, "option": S, "also": S, "state": S, "why": S, "proof": S})
SYSTEM = "You check exam questions and trust nothing that is printed."


def solve(item: dict[str, Any], model: Model) -> dict[str, Any]:
    """One model's view of one question, with its program run. The key is not shown to it."""
    d = plain(model.ask(render("audit.md", question=item["question"], options="\n".join(item["options"])), AUDIT, SYSTEM).data)
    proved = None
    if d["proof"].strip():
        try:
            v = call(code(d["proof"]), {}, seconds=6.0)
            vals = v if isinstance(v, list) else [v]
            hit = [LABELS[i] for i, o in enumerate(item["options"]) if any(exact.read_value(o) is not None and exact.same(exact.read_value(o), y) for y in vals)]
            proved = {"value": exact.show(vals[0]) if vals else "", "options": hit, "found": len(vals)}
        except Exception as e:  # noqa: BLE001 - a program that does not run is no evidence either way
            proved = {"error": type(e).__name__}
    said = d["option"].strip()
    return {"model": model.name, "option": "none" if said.lower() == "none" else said[:1].upper(), "also": d["also"], "state": d["state"], "answer": d["answer"], "why": d["why"], "proof": proved}


def judge(item: dict[str, Any], reads: list[dict[str, Any]]) -> str:
    """'sound', 'faulty', or 'look' when the two do not agree."""
    reads = [r for r in reads if "option" in r]
    if len(reads) < 2:
        return "look"
    agree = len({r["option"] for r in reads}) == 1
    if agree and reads[0]["option"] == item["key"] and all(r["state"] == "sound" for r in reads):
        return "sound"
    if (agree and reads[0]["option"] != item["key"]) or all(r["state"] != "sound" for r in reads):
        return "faulty"
    return "look"


def mark(item: dict[str, Any], models: Iterable[Model]) -> dict[str, Any]:
    reads = []
    for m in models:
        try:
            reads.append(solve(item, m))
        except Exception as e:  # noqa: BLE001 - a lost answer sends the question to a person
            reads.append({"model": m.name, "error": f"{type(e).__name__}: {e}"[:120]})
    return {"id": item["id"], "key": item["key"], "reads": reads, "verdict": judge(item, reads)}


def load(path: str | Path) -> list[dict[str, Any]]:
    """A CSV with the columns question, A, B, C, D (E if there is one) and key, or JSON with question, options and key."""
    p = Path(path)
    if p.suffix.lower() == ".json":
        rows = json.loads(p.read_text(encoding="utf-8"))
        return [{"id": str(r.get("id") or n), "question": r["question"], "options": r["options"], "key": str(r["key"]).strip().upper()[:1]} for n, r in enumerate(rows, 1)]
    out = []
    with p.open(encoding="utf-8-sig", newline="") as f:
        for n, r in enumerate(csv.DictReader(f), 1):
            low = {k.strip().lower(): (v or "").strip() for k, v in r.items() if k}
            opts = [f"{x}) {low[x.lower()]}" for x in "ABCDE" if low.get(x.lower())]
            out.append({"id": low.get("id") or str(n), "question": low["question"], "options": opts, "key": re.sub(r"[^A-E]", "", low["key"].upper())[:1]})
    return out

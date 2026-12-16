"""The sentences that carry figures, in one place, so the website and the documents cannot disagree."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "evals" / "results"
SMALL = ("none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


def read(name: str) -> Any:
    p = RESULTS / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def pct(x: float | None) -> str:
    return "n/a" if x is None else f"{round(x * 100)}%"


def words(n: int) -> str:
    return SMALL[n] if 0 <= n < len(SMALL) else str(n)


def tally(v: dict[str, int]) -> str:
    """How the bank divides, as a sentence that stays right when the numbers move."""
    stands, waits, struck = v.get("stands", 0), v.get("waits", 0), v.get("struck", 0)
    out = f"{stands} stand and {waits} wait for a person" if not struck else f"{stands} stand, {waits} wait for a person and {words(struck)} {'was' if struck == 1 else 'were'} struck and kept as a warning"
    return out + "."


def level(s: dict[str, Any]) -> dict[str, Any]:
    v = s["level"]
    out = {
        "lead": f"The writer was asked for a level. Two readers who were not told it gave one of their own. They agree on {v['same']['k']} of {v['n']} questions, and when they differ the readers nearly always say easier.",
        "table": v["table"],
        "notes": ["Strong models find everything easy, so their ratings run low. I would use them to flag a question and never to print a level on one."],
    }
    sh = v["solved_by_asked"]
    get = lambda k: (sh.get(str(k)) or sh.get(k) or {}).get("share")  # noqa: E731
    if v.get("panel_n"):
        out["notes"].append(f"Weak models are more useful here, because they fail. On questions asked for at level 1, 2 and 3, small open models were right {pct(get(1))}, {pct(get(2))} and {pct(get(3))} of the time.")
    out["notes"].append("Students settle it. About 200 attempts on a question say more about its level than any model on this page, so the stored level is a starting value that real attempts should replace.")
    return out


def cost(s: dict[str, Any], fresh: dict[str, Any]) -> dict[str, Any]:
    c = s["cost"]
    return {
        "lines": [
            f"A Quant question costs about ₹{c['qa_rupees']:.0f} in model calls: a draft, sometimes a repair, and two blind readings. {c['first_try']['k']} of {c['first_try']['n']} were accepted on the first draft, and the whole trip takes about {c['qa_median_s']} seconds.",
            f"A question in a logic set comes to about ₹{c['set_rupees']:.0f}. A reading question costs about ₹{c['reading_rupees']:.0f}, because the passage is read again with lines cut out and answered five times without the passage.",
            "The checks written in code cost nothing and finish in well under a second. They run first, so a broken draft never reaches a paid reader.",
            f"New numbers for an old question are free. {fresh['k']} of the {fresh['n']} Quant questions can be given new numbers, proved again and marked again today, with no model in the room.",
        ]
    }


def accuracy(s: dict[str, Any]) -> dict[str, Any] | None:
    a = s.get("accuracy")
    if not a or not a["models"]:
        return None
    notes = read("notes.json") or {}
    return {"models": a["models"], "note": notes.get("accuracy", "")}


def audit() -> dict[str, Any] | None:
    notes = read("notes.json") or {}
    return notes.get("audit")

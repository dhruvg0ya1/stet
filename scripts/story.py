"""The sentences that carry figures, in one place, so the website and the documents cannot disagree."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "evals" / "results"
FAMILY = {"gemma4:e4b": "Gemma 4 E4B", "qwen3.5:9b": "Qwen 3.5 9B", "qwen3.5:2b": "Qwen 3.5 2B"}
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


def accuracy(s: dict[str, Any]) -> dict[str, Any]:
    a, two = s.get("accuracy") or {}, s["second_proof"]
    inside = f"For each Quant question another model wrote its own program, from the printed words alone. {two['k']} of {two['n']} reached the key and nothing else."
    if two["k"] < two["n"]:
        inside += " " + (read("notes.json") or {}).get("second_proof", "")
    outside = "The authors of both programs belong to one family of models, though, and a family can share a blind spot. So open-weights models from other labs sat the whole paper on free GitHub machines. They saw the question and the options and nothing else, and nothing they said went back into the bank."
    return {"models": a.get("models") or [], "note": (read("notes.json") or {}).get("accuracy", ""), "inside": inside, "outside": outside}


NAMES = {"claude-haiku-5-5": "Haiku 5.5", "claude-sonnet-5-5": "Sonnet 5.5", "claude-opus-5-5": "Opus 5.5"}


def guessing(s: dict[str, Any]) -> dict[str, Any]:
    """The reading questions without their passage: each batch, and who was doing the guessing."""
    b, now = read("before.json") or {}, s["closed_book"]
    first, second = b["closed_book"], b["second_batch"]
    batches = [
        {"name": "First batch, written with no thought of guessing", "rows": [{"who": "Haiku 5.5", "k": first["right"], "n": first["of"]}]},
        {"name": "Second batch, wrong options chosen to fool Haiku 5.5", "rows": [{"who": "Haiku 5.5", "k": second["right"], "n": second["of"]}, {"who": "Sonnet 5.5, not consulted", "k": second["other"]["right"], "n": second["other"]["of"]}]},
        {"name": f"In the bank now, wrong options chosen to fool {NAMES.get(now['model'], now['model'])}", "rows": [{"who": NAMES.get(now["model"], now["model"]), "k": now["right"], "n": now["of"]}]},
    ]
    if now.get("other"):
        batches[2]["rows"].append({"who": f"{NAMES.get(now['other']['model'], now['other']['model'])}, not consulted", "k": now["other"]["right"], "n": now["other"]["of"]})
    for m, v in (read("second-family.json") or {}).items():
        if v["guess"]["of"]:
            batches[2]["rows"].append({"who": f"{FAMILY.get(m, m)}, another lab", "k": v["guess"]["right"], "n": v["guess"]["of"]})
    return {"batches": batches, "note": (read("notes.json") or {}).get("guessing", "")}


def missing() -> dict[str, Any] | None:
    """Who noticed the cut phrase: the blind reader, the second program, or a model from another lab."""
    rows = [r for r in read("faults-rows.json") or [] if r["fault"] == "loosened"]
    if not rows or "by_second_proof" not in rows[0]:
        return None
    n = len(rows)
    out = [{"name": "One small model reads it blind", "k": sum(r["by_reader"] for r in rows), "n": n}, {"name": "Another model writes a program from the print alone", "k": sum(r["by_second_proof"] for r in rows), "n": n}, {"name": "Either of them", "k": sum(r["caught"] for r in rows), "n": n}]
    other = read("second-family.json") or {}
    for m, v in other.items():
        out.append({"name": f"{FAMILY.get(m, m)}, asked if anything is missing", "k": v["caught"]["k"], "n": v["caught"]["n"], "wolf": v["cried_wolf"]})
    return {"rows": out, "note": (read("notes.json") or {}).get("missing", "")}


def audit() -> dict[str, Any] | None:
    """The public bank: what was flagged, with the question as it is printed there."""
    a = (read("notes.json") or {}).get("audit")
    if not a:
        return None
    items = {x["id"]: x for x in read("aqua-sample.json") or []}
    shown = [{**x, "question": items[x["id"]]["question"], "options": [o.replace(")", "  ", 1) for o in items[x["id"]]["options"]], "key": items[x["id"]]["key"]} for x in a["examples"]]
    head = "| Question | What it asks | Printed key | What is wrong |\n|---|---|---|---|\n"
    text = f"{a['lead']}\n\n{head}" + "\n".join(f"| {f[0].rsplit('-', 1)[1]} | {f[1]} | {f[2]} | {f[3]} |" for f in a["faults"]) + f"\n\n{a['note']}"
    return {"lead": a["lead"], "examples": shown, "note": a["note"], "text": text, "count": len(a["faults"]), "drawn": len(items)}

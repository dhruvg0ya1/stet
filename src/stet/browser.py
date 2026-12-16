"""The doors the website knocks on. JSON in, JSON out, nothing but the standard library behind them."""

from __future__ import annotations

import json
import random
from typing import Any

from stet import exact
from stet.checks import check_maths, proof_values, verdict
from stet.desk import MATHS, Brief, assemble, complaints, prompt, render
from stet.question import option_values, params, printed, values


def _report(q: dict[str, Any]) -> dict[str, Any]:
    marks = check_maths(q)
    out: dict[str, Any] = {"marks": [m.dict() for m in marks], **verdict(marks), "question": q}
    try:
        out["printed"] = printed(q)
    except Exception as e:  # noqa: BLE001 - shown to the person at the bench
        out["problem"] = f"{type(e).__name__}: {e}"
    return out


def check(text: str) -> str:
    return json.dumps(_report(json.loads(text)), ensure_ascii=False)


def _near(v: Any, rng: random.Random) -> Any:
    """Another number of the same kind: round numbers stay round, small ones stay small."""
    if not isinstance(v, int):
        return v
    step = next((s for s in (1000, 500, 100, 50, 10, 5) if v and v % s == 0 and abs(v) >= 2 * s), 1)
    n = v // step
    return max(1, n + rng.randint(-max(1, n // 2), max(2, n // 2))) * step


def sibling(text: str, seed: int = 0, tries: int = 400) -> str:
    """The same question with fresh numbers, proved again. No model is involved, so it costs nothing."""
    for strict in (True, False):  # first look for numbers as clean as the original's
        r = _sibling(text, seed, tries, strict)
        if r:
            return json.dumps(r, ensure_ascii=False)
    return json.dumps({"problem": "No other clean numbers turned up for this one."})


def _sibling(text: str, seed: int, tries: int, strict: bool) -> dict[str, Any] | None:
    q = json.loads(text)
    q.pop("evidence", None)
    rng = random.Random(seed)
    base = params(q)
    whole = isinstance(exact.tidy(values(q)["answer"]), int)
    tidy_options = strict and all(isinstance(x, int) for x in option_values(q))
    for _ in range(tries):
        new = {k: _near(v, rng) for k, v in base.items()}
        if new == base:
            continue
        c = {**q, "params": new}
        try:
            v = values(c)
            opts = option_values(c, v) if c.get("options") else []
            if exact.is_rational(v["answer"]) and (v["answer"] <= 0 or (whole and not isinstance(v["answer"], int))):
                continue
            if tidy_options and not all(isinstance(x, int) for x in opts):
                continue
            if any(exact.is_rational(x) and (x <= 0 or (whole and not isinstance(x, int) and x.denominator > 10)) for x in opts):
                continue
            if any(exact.is_rational(x) and not isinstance(x, int) and x.denominator > 20 for k, x in v.items() if k not in base):
                continue
            found = proof_values(c, seconds=2.0)
            if len(found) != 1 or not exact.same(found[0], v["answer"]):
                continue
        except Exception:  # noqa: BLE001, S112 - these numbers do not work; try others
            continue
        r = _report(c)
        if not any(m["status"] == "fail" for m in r["marks"]):
            return r
    return None


def ask(topic: str, skill: str, lod: int, fmt: str, cards: str = "") -> str:
    """The exact prompt and answer shape the desk uses, for a model called from the browser."""
    text = render("write_maths.md", topic=topic, skill=skill, lod=lod, format="multiple choice, four options" if fmt == "mcq" else "typed answer, a whole number", levels=prompt("levels.md"), hard=prompt("level_three.md") if lod == 3 else "", cards=cards or "(nothing)", avoid="(nothing yet)", example=prompt("example_maths.json"))
    return json.dumps({"system": prompt("system_write.md"), "prompt": text, "schema": MATHS})


def take(topic: str, skill: str, lod: int, fmt: str, reply: str) -> str:
    """Marks what the model sent back, and writes the note it would get if something failed."""
    b = Brief(f"live-{abs(hash(reply)) % 10000}", topic, skill, lod, fmt)
    try:
        q = assemble(b, json.loads(reply))
    except (KeyError, StopIteration, TypeError, ValueError) as e:
        return json.dumps({"problem": f"The answer came back in the wrong shape: {e}"})
    r = _report(q)
    marks = check_maths(q)
    if any(m.status == "fail" for m in marks):
        draft = {k: q[k] for k in ("stem", "params", "let", "answer", "options", "slips", "proof", "solution") if k in q}
        r["retry"] = render("repair_maths.md", topic=topic, skill=skill, lod=lod, format=fmt, draft=json.dumps(draft, ensure_ascii=False), marks=complaints(marks))
    return json.dumps(r, ensure_ascii=False)

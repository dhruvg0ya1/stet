"""The shape of a question, and how it is printed.

Numbers are stored once, by name. The stem, the options and the working refer to those names in double brackets, as in
"a rise of [[r]]%", and the engine fills them in. So the number a student reads, the number the proof uses and the number in the
explanation cannot drift apart.
"""

from __future__ import annotations

import copy
import re
from typing import Any

from stet import exact
from stet.sandbox import evaluate

LABELS = "ABCDE"
SECTIONS = {"QA": "Quantitative Ability", "DILR": "Data Interpretation and Logical Reasoning", "VARC": "Verbal Ability and Reading Comprehension"}
_SLOT = re.compile(r"\[\[\s*(.+?)\s*(?:\|\s*(\w+)\s*)?\]\]")

Question = dict[str, Any]


def params(q: Question) -> dict[str, Any]:
    """The given numbers. Decimals are stored as text so they stay exact."""
    out: dict[str, Any] = {}
    for name, v in (q.get("params") or {}).items():
        out[name] = evaluate(v, {}) if isinstance(v, str) else exact.tidy(v)
    return out


def values(q: Question, given: dict[str, Any] | None = None) -> dict[str, Any]:
    """The given numbers and everything the worked solution derives from them, in order."""
    env = dict(given if given is not None else params(q))
    for name, expr in q.get("let") or []:
        env[name] = evaluate(expr, env)
    if q.get("answer") is not None and not isinstance(q["answer"], (int, float)):
        env["answer"] = evaluate(str(q["answer"]), env)
    elif q.get("answer") is not None:
        env["answer"] = exact.tidy(q["answer"])
    return env


def fill(text: str, env: dict[str, Any], tex: bool = False) -> str:
    """Puts the numbers into a sentence. tex=True prints fractions for maths mode."""

    def one(m: re.Match) -> str:
        maths = tex or _in_maths(text, m.start())
        style = m[2] or ("tex" if maths else "")
        return exact.show(evaluate(m[1], env), "texfrac" if maths and style == "frac" else style)

    return _SLOT.sub(one, text)


def _in_maths(text: str, at: int) -> bool:
    return text[:at].count("$") % 2 == 1


def slots(text: str) -> list[str]:
    return [m[1] for m in _SLOT.finditer(text)]


def loose_numbers(text: str) -> list[str]:
    """Numbers typed straight into the text instead of being filled in. Each one is a number the proof does not know about."""
    bare = _SLOT.sub(" ", text)
    bare = re.sub(r"\^\{?\d+\}?|_\{?\d+\}?|\\[A-Za-z]+", " ", bare)
    return re.findall(r"(?<![\w.])\d[\d,]*(?:\.\d+)?", bare)


def option_values(q: Question, env: dict[str, Any] | None = None) -> list[Any]:
    """The exact value behind each option (None for options that are words)."""
    env = env or values(q)
    out = []
    for o in q.get("options") or []:
        out.append(evaluate(o["expr"], env) if o.get("expr") else exact.read_value(o.get("text", "")))
    return out


def printed(q: Question, given: dict[str, Any] | None = None) -> Question:
    """The question as a student sees it: every slot filled, nothing left to work out."""
    out = copy.deepcopy(q)
    if q.get("section") != "QA":
        return out
    env = values(q, given)
    out["stem"] = fill(q["stem"], env)
    for o in [*(out.get("options") or []), *(out.get("slips") or [])]:
        o["text"] = fill(o["text"], env)
        if o.get("slip"):
            o["slip"] = fill(o["slip"], env)
    sol = out.get("solution") or {}
    for field in ("idea", "shortcut", "remember"):
        if sol.get(field):
            sol[field] = fill(sol[field], env)
    for step in sol.get("steps") or []:
        step["say"] = fill(step["say"], env)
        if step.get("tex"):
            step["tex"] = fill(step["tex"], env, tex=True)
    out["params"] = {k: exact.show(v) for k, v in (given or params(q)).items()}
    out["answer_text"] = exact.show(env["answer"]) if "answer" in env else None
    return out


def key_index(q: Question) -> int | None:
    k = q.get("key")
    return LABELS.index(k) if isinstance(k, str) and k in LABELS else None


def key_text(q: Question) -> str:
    """The keyed answer in words: the option's text, or the typed answer."""
    i = key_index(q)
    if i is not None and q.get("options") and i < len(q["options"]):
        return q["options"][i]["text"]
    return str(q.get("answer_text") or q.get("answer") or "")

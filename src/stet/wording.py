"""Reads the question the way a tired candidate would, and lists what could trip them.

These are plain pattern checks. None of them can strike a question on its own; they point a person at a phrase.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from stet.question import Question, fill, key_index, loose_numbers, slots, values
from stet.sandbox import names_in, params_used


@dataclass(frozen=True)
class Note:
    code: str
    phrase: str
    why: str


_ALWAYS = [
    ("none-of-these", r"\b(none|all|both|any) of (the above|these|them)\b", "CAT options do not use this. It also hides a missing answer."),
    ("dollar", r"(?<!\\)\\\$\s?\d|\bdollars?\b|\bUSD\b", "Use rupees in an Indian paper."),
    ("doubled-word", r"\b(\w+)\s+\1\b", "A word is printed twice."),
    ("soft-not", r"\bwhich (?:one )?(?:of the following )?(?:\w+ ){0,3}(?:is|are|can|could|does|will|would|must) not\b", "Print NOT in capitals, as CAT does, so nobody reads past it."),
    ("soft-except", r"\ball of the following\b.*\bexcept\b", "Print EXCEPT in capitals."),
    ("vague-round", r"\b(approximately|nearly|roughly|about how|closest to)\b", "Say how far to round, or two options may both look right."),
]  # fmt: skip


def maths(q: Question) -> list[Note]:
    env = values(q)
    stem = fill(q["stem"], env)
    notes = _common(stem)
    known = {"0", "1", "2", "60", "100"} | set(re.findall(r"\d+", (q.get("proof") or "") + " ".join(x[1] for x in q.get("let") or [])))
    for n in loose_numbers(q["stem"]):
        if n.replace(",", "").strip(".") not in known:
            notes.append(Note("loose-number", n, "This number is typed into the sentence, so the proof does not know about it."))
    used = params_used(q.get("proof") or "")
    for name in q.get("params") or {}:
        in_stem = any(name in names_in(s) for s in slots(q["stem"]))
        if not in_stem:
            notes.append(Note("hidden-number", name, "The proof uses a number the student is never told."))
        elif used and name not in used:
            notes.append(Note("spare-number", name, "The proof never uses this number. Either it is a red herring or the proof has skipped a condition."))
    if re.search(r"\bbetween\b", stem) and re.search(r"\bhow many\b|\bnumber of\b", stem, re.I) and not re.search(r"inclusive|exclusive|both included|excluding|including", stem, re.I) and re.search(r"between\s+(?:\$?\\?₹?\s?)?\d", stem):
        notes.append(Note("between", "between", "Are the two ends counted? Say so."))
    if len(stem.split()) > 110:
        notes.append(Note("long-stem", f"{len(stem.split())} words", "Most Quant stems in CAT are under 80 words."))
    if q.get("options"):
        texts = [fill(o["text"], env) for o in q["options"]]
        notes += _options(texts, key_index(q))
    return notes


def words(stem: str, options: list[str], key: int | None) -> list[Note]:
    """For logic and verbal questions."""
    return _common(stem) + (_options(options, key) if options else [])


def _common(stem: str) -> list[Note]:
    notes = []
    for code, pattern, why in _ALWAYS:
        m = re.search(pattern, stem, re.I)
        if m and not (code in ("soft-not", "soft-except") and re.search(r"\bNOT\b|\bEXCEPT\b", m[0])):
            if code == "doubled-word" and m[1].lower() in ("that", "had", "is"):
                continue
            notes.append(Note(code, m[0], why))
    if not re.search(r"\?|:\s*$|\b(is|are|equals?|be|find|enter|type)\b[^.]*[.:_]*\s*$", stem.strip(), re.I):
        notes.append(Note("no-question", stem[-40:], "The stem ends without asking anything."))
    if "[[" in stem or "]]" in stem:
        notes.append(Note("unfilled", "[[", "A blank was never filled in."))
    return notes


def _options(texts: list[str], key: int | None) -> list[Note]:
    notes = []
    for t in texts:
        m = re.search(_ALWAYS[0][1], t, re.I)
        if m:
            notes.append(Note("none-of-these", t, _ALWAYS[0][2]))
    if key is not None and len(texts) > 2:
        lengths = [len(t) for t in texts]
        others = [n for i, n in enumerate(lengths) if i != key]
        if min(lengths) > 25 and lengths[key] > 1.45 * max(others):
            notes.append(Note("length-cue", texts[key][:60], "The right option is much longer than the rest. Candidates pick up on that."))
    return notes

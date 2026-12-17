"""Finds a question that has been asked before in other clothes.

Three layers, because each one misses what the next one catches:

  words      shared three-word runs, with the numbers masked. Catches a copy with light edits.
  meaning    embedding distance on the printed text. Catches a paraphrase.
  behaviour  give both questions the same numbers. If they always return the same answer they are the same question,
             whatever the story is about. Catches a trains question rewritten as a question about pipes.
"""

from __future__ import annotations

import itertools
import math
import random
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from typing import Any

from stet import exact
from stet.question import Question, fill, params, values
from stet.sandbox import evaluate

WORDS_LIMIT = 0.55
MEANING_LIMIT = 0.84  # about one question in twenty has an innocent neighbour closer than this (evals/retrieval.py)
_STOP = set(["a", "an", "the", "of", "to", "in", "on", "at", "is", "are", "was", "were", "be", "and", "or", "for", "with", "by", "from", "that", "this", "which", "what", "how", "many", "much", "if", "then", "than", "as", "it", "its", "their", "his", "her", "he", "she", "they", "each"])


def mask(text: str) -> str:
    """Numbers, money and maths become a hash, so two versions with different figures look alike."""
    t = re.sub(r"\[\[.*?\]\]", " # ", text)
    t = re.sub(r"\$[^$]*\$", " # ", t)
    t = re.sub(r"(?:₹|Rs\.?|\$)?\s?\d[\d,]*(?:\.\d+)?(?:/\d+)?\s?%?", " # ", t)
    return re.sub(r"\s+", " ", t).strip()


def shingles(text: str, n: int = 3) -> set[str]:
    tokens = [w for w in re.findall(r"[a-z]+|#", mask(text).lower()) if w not in _STOP]
    return {" ".join(tokens[i : i + n]) for i in range(max(1, len(tokens) - n + 1))}


def overlap(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


_POINTS = 7


@lru_cache(maxsize=16)
def _numbers(k: int) -> list[tuple[int, ...]]:
    """The same test numbers for every question with k given numbers."""
    rng = random.Random(20261217 + k)
    primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71]
    return [tuple(rng.sample(primes, k)) for _ in range(_POINTS)]


def behaviour(q: Question) -> frozenset[str]:
    """What the question answers when every question is given the same numbers, for each order of feeding them in.

    Two questions share an entry exactly when one formula turns into the other by renaming its numbers. How the formula was
    written makes no difference: a*(1 + r/100) and a*(100 + r)/100 give the same entry.
    """
    names = list((q.get("params") or {}).keys())
    k = len(names)
    if not 1 <= k <= 5 or not q.get("let") and not q.get("answer"):
        return frozenset()
    prints = set()
    for order in itertools.permutations(range(k)):
        row = []
        for point in _numbers(k):
            given = {name: point[order[i]] for i, name in enumerate(names)}
            try:
                v = values(q, given)["answer"]
                row.append(exact.show(v, "frac") if exact.is_rational(v) else f"{float(v):.9g}")
            except Exception:  # noqa: BLE001 - a test number outside the question's domain is just skipped
                row.append("-")
        if sum(c != "-" for c in row) >= 4 and len(set(row)) > 2:
            prints.add("|".join(row))
    return frozenset(prints)


def shape(puzzle_spec: dict[str, Any]) -> list[str]:
    """A logic set reduced to its bones: how many things, how many places, what kinds of clue."""
    sizes = sorted(len(str(v)) if isinstance(v, str) else len(v) for v in puzzle_spec["vars"].values())
    names = sorted(puzzle_spec["vars"], key=len, reverse=True)
    kinds = []
    for r in puzzle_spec.get("rules") or []:
        e = r["expr"]
        for n in names:
            e = re.sub(rf"\b{re.escape(n)}\b", "v", e)
        kinds.append(re.sub(r"\d+", "#", re.sub(r"\s+", "", e)))
    return [f"vars:{len(names)}", f"sizes:{sizes}", *sorted(kinds)]


@dataclass(frozen=True)
class Match:
    other: str
    layer: str
    score: float
    text: str = ""


@dataclass
class Entry:
    id: str
    text: str
    words: set[str]
    behaviour: frozenset[str] = frozenset()
    vector: Sequence[float] | None = None


class Bank:
    """Everything a new question is compared with: our own questions and, if loaded, a public set."""

    def __init__(self, entries: Iterable[Entry] = ()):
        self.entries = list(entries)

    @staticmethod
    def entry(q: Question, vector: Sequence[float] | None = None) -> Entry:
        if q.get("section") == "QA" and q.get("params"):
            text = fill(q["stem"], values(q))
            return Entry(q["id"], text, shingles(q["stem"]), behaviour(q), vector)
        text = q.get("stem") or q.get("setup") or ""
        return Entry(q["id"], text, shingles(text), frozenset(), vector)

    def nearest(self, e: Entry, skip: set[str] = frozenset()) -> list[Match]:  # type: ignore[assignment]
        """The closest match on each layer, strongest first."""
        best: dict[str, Match] = {}
        for o in self.entries:
            if o.id == e.id or o.id in skip:
                continue
            scores = {"words": overlap(e.words, o.words)}
            if e.vector is not None and o.vector is not None:
                scores["meaning"] = cosine(e.vector, o.vector)
            if e.behaviour and o.behaviour and e.behaviour & o.behaviour:
                scores["behaviour"] = 1.0
            for layer, s in scores.items():
                if layer not in best or s > best[layer].score:
                    best[layer] = Match(o.id, layer, round(s, 4), o.text)
        order = {"behaviour": 0, "words": 1, "meaning": 2}
        return sorted(best.values(), key=lambda m: order[m.layer])


def is_repeat(m: Match) -> bool:
    return m.layer == "behaviour" or (m.layer == "words" and m.score >= WORDS_LIMIT) or (m.layer == "meaning" and m.score >= MEANING_LIMIT)


__all__ = ["Bank", "Entry", "Match", "behaviour", "cosine", "evaluate", "is_repeat", "mask", "overlap", "params", "shape", "shingles", "Fraction"]

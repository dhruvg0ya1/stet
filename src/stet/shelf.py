"""The reference shelf: short cards a question can be checked against, and the search that finds the right one.

Each card states one fact, when it applies and the usual slips. Where the fact is a formula the card carries a test, and the
test suite tries it on hundreds of random numbers. A wrong formula on the shelf would quietly poison every question that
leans on it, so the shelf has to earn its place as well.

There are three ways to search it: BM25 on words, cosine on embeddings, and the two rankings joined. Measured on searches it had never
seen (evals/results/retrieval.json), joining them was no better than embeddings alone. So embeddings are the default wherever the
vectors are at hand, and words are the fallback.
"""

from __future__ import annotations

import json
import math
import random
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from stet.puzzle import domain
from stet.sandbox import evaluate

ROOT = Path(__file__).resolve().parents[2]
CARDS = ROOT / "shelf" / "cards.json"
VECTORS = ROOT / "shelf" / "vectors.json"
ASK = "Represent this sentence for searching relevant passages: "  # bge wants this in front of a query, not of a card


@dataclass(frozen=True)
class Card:
    id: str
    topic: str
    title: str
    says: str
    when: str
    slips: tuple[str, ...] = ()
    test: dict[str, Any] | None = None
    also: tuple[str, ...] = ()

    @property
    def text(self) -> str:
        """What gets indexed. The other names are there for the student who has forgotten the real one."""
        names = f"{'; '.join(self.also)}. " if self.also else ""
        return f"{self.title}. {names}{self.says} {self.when} {' '.join(self.slips)}"

    def brief(self) -> str:
        """What the writer is shown."""
        return f"[{self.id}] {self.title}. {self.says} Use it when: {self.when} Usual slips: {'; '.join(self.slips) or 'none noted'}."


def load(path: Path = CARDS) -> list[Card]:
    return [Card(c["id"], c["topic"], c["title"], c["says"], c["when"], tuple(c.get("slips") or ()), c.get("test"), tuple(c.get("also") or ())) for c in json.loads(Path(path).read_text(encoding="utf-8"))]


def try_card(card: Card, rounds: int = 200, seed: int = 7) -> dict[str, Any] | None:
    """Runs the card's test on random numbers. Returns the first numbers that break it, or None."""
    if not card.test:
        return None
    rng = random.Random(f"{seed}:{card.id}")
    doms = {k: domain(v) for k, v in card.test["vars"].items()}
    done = 0
    for _ in range(rounds * 40):
        given = {k: rng.choice(v) for k, v in doms.items()}
        if card.test.get("given") and not evaluate(card.test["given"], given):
            continue
        done += 1
        if not evaluate(card.test["claim"], given):
            return given
        if done >= rounds:
            break
    return None if done else {"never": "no numbers met the card's own condition"}


_WORD = re.compile(r"[a-z]+|\d+")
_STOP = set(["a", "an", "the", "of", "to", "in", "on", "at", "is", "are", "was", "were", "be", "and", "or", "for", "with", "by", "from", "that", "this", "which", "what", "how", "it", "its", "as", "if", "then", "than", "do", "does", "did", "not", "can", "will", "has", "have", "had", "i", "my", "me", "you", "your", "we", "our", "so", "but"])


def stem(w: str) -> str:
    for end in ("ations", "ation", "ings", "ing", "ies", "ied", "es", "ed", "s", "ly"):
        if w.endswith(end) and len(w) - len(end) >= 4:
            return w[: -len(end)] + ("y" if end in ("ies", "ied") else "")
    return w


def words(text: str) -> list[str]:
    t = re.sub(r"\\[a-z]+|[${}]", " ", text.lower())
    return [stem(w) for w in _WORD.findall(t) if w not in _STOP and not w.isdigit()]


class BM25:
    def __init__(self, docs: Sequence[str], k1: float = 1.4, b: float = 0.6):
        self.k1, self.b = k1, b
        self.tf = [Counter(words(d)) for d in docs]
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = sum(self.len) / max(1, len(docs))
        df: Counter[str] = Counter()
        for c in self.tf:
            df.update(c.keys())
        n = len(docs)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}

    def scores(self, query: str) -> list[float]:
        q = Counter(words(query))
        out = []
        for c, n in zip(self.tf, self.len, strict=True):
            s = 0.0
            for w, qf in q.items():
                f = c.get(w)
                if f:
                    s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * n / self.avg)) * min(qf, 2)
            out.append(s)
        return out


class Embedder(Protocol):
    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


class FastEmbed:
    """Small local model, no key, runs on a CPU."""

    def __init__(self, model: str = "BAAI/bge-small-en-v1.5"):
        from fastembed import TextEmbedding

        self.model = TextEmbedding(model)

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [v.tolist() for v in self.model.embed(list(texts))]


def rrf(rankings: Sequence[Sequence[int]], k: int = 20, weights: Sequence[float] | None = None) -> list[int]:
    """Reciprocal rank fusion: a card near the top of either list ends near the top."""
    total: dict[int, float] = {}
    for r, w in zip(rankings, weights or [1.0] * len(rankings), strict=True):
        for pos, i in enumerate(r):
            total[i] = total.get(i, 0.0) + w / (k + pos + 1)
    return sorted(total, key=lambda i: -total[i])


def ready() -> Shelf:
    """The shelf as the desk uses it: by meaning if the vectors and fastembed are there, by words if not."""
    cards = load()
    if not VECTORS.exists():
        return Shelf(cards)
    table = json.loads(VECTORS.read_text(encoding="utf-8"))["cards"]
    if any(c.id not in table for c in cards):
        return Shelf(cards)
    try:
        return Shelf(cards, [table[c.id] for c in cards], FastEmbed())
    except ImportError:
        return Shelf(cards)


@dataclass
class Shelf:
    cards: list[Card]
    vectors: list[list[float]] | None = None
    embedder: Embedder | None = None
    bm25: BM25 = field(init=False)

    def __post_init__(self) -> None:
        self.bm25 = BM25([c.text for c in self.cards])
        self.by_id = {c.id: c for c in self.cards}

    def order(self, query: str, how: str = "", qvec: Sequence[float] | None = None) -> list[int]:
        """Card positions, best first. how is 'words', 'meaning' or 'both'. Left empty, it is the best one available."""
        how = how or ("meaning" if self.vectors is not None and (self.embedder or qvec is not None) else "words")
        n = range(len(self.cards))
        lists = []
        if how in ("words", "both"):
            s = self.bm25.scores(query)
            lists.append(sorted(n, key=lambda i: -s[i]))
        if how in ("meaning", "both") and self.vectors is not None:
            v = qvec if qvec is not None else self.embedder.embed([ASK + query])[0] if self.embedder else None
            if v is not None:
                from stet.clones import cosine

                d = [cosine(v, x) for x in self.vectors]
                lists.append(sorted(n, key=lambda i: -d[i]))
        if not lists:
            raise ValueError("no index for that kind of search")
        return lists[0] if len(lists) == 1 else rrf(lists)

    def find(self, query: str, k: int = 4, topic: str | None = None, **kw: Any) -> list[Card]:
        got = [self.cards[i] for i in self.order(query, **kw)]
        if topic:  # same-topic cards first, without hiding a better card from elsewhere
            got = sorted(got[: k * 3], key=lambda c: c.topic != topic)
        return got[:k]

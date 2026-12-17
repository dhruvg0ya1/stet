"""Would a bigger search model be worth its size?

Every contender puts the same cards in order for the same searches. There are two kinds. An embedder turns the card and the search into
vectors and compares those. A second reader takes the ten best cards of a first search and reads each one next to what was asked, which
is slower and often surer. The larger ones do not fit on a small laptop, so this runs on a free GitHub machine.

Only the order of the cards is kept. The figures are worked out from that by evals/retrieval.py, with none of these models at hand.

    python evals/contenders.py [--only minilm]
"""

from __future__ import annotations

import argparse
import time
from collections.abc import Callable
from typing import Any

from common import RESULTS, read, save

from stet.clones import cosine
from stet.shelf import ASK, Shelf, load

DEPTH = 10
EMBED = {
    "bge-small": ("BAAI/bge-small-en-v1.5", ASK, ""),
    "bge-base": ("BAAI/bge-base-en-v1.5", ASK, ""),
    "bge-large": ("BAAI/bge-large-en-v1.5", ASK, ""),
    "nomic": ("nomic-ai/nomic-embed-text-v1.5", "search_query: ", "search_document: "),
    "mxbai-large": ("mixedbread-ai/mxbai-embed-large-v1", ASK, ""),
}
READERS = {"minilm": "Xenova/ms-marco-MiniLM-L-6-v2", "minilm-12": "Xenova/ms-marco-MiniLM-L-12-v2", "bge-reader": "BAAI/bge-reranker-base", "jina-turbo": "jinaai/jina-reranker-v1-turbo-en"}


def clock(f: Callable[[], Any], n: int) -> tuple[Any, float]:
    t = time.perf_counter()
    out = f()
    return out, round(1000 * (time.perf_counter() - t) / n, 1)


def main() -> None:
    from fastembed import TextEmbedding
    from fastembed.rerank.cross_encoder import TextCrossEncoder

    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=[])
    a = ap.parse_args()
    want = lambda k: not a.only or k in a.only  # noqa: E731
    cards, asked = load(), read(RESULTS / "queries.json")
    texts = [c.text for c in cards]
    out: dict[str, Any] = {x["name"]: x for x in read(RESULTS / "contenders.json")}
    first: dict[str, list[list[int]]] = {}

    def keep(name: str, kind: str, model: str, orders: list[list[int]], ms: float) -> None:
        out[name] = {"name": name, "kind": kind, "model": model, "ms": ms, "top": [[cards[i].id for i in o[:DEPTH]] for o in orders]}
        right = sum(o[0] == q["card"] for o, q in zip(out[name]["top"], asked, strict=True))
        print(f"{name:28} {right}/{len(asked)} first, {ms} ms a search", flush=True)

    for name, (model, ask, doc) in EMBED.items():
        if not (want(name) or (name == "bge-small" and any(want(r) for r in READERS))):
            continue
        m = TextEmbedding(model)
        vs = [v.tolist() for v in m.embed([doc + t for t in texts])]
        qs, ms = clock(lambda m=m, ask=ask: [next(iter(m.embed([ask + q["text"]]))).tolist() for q in asked], len(asked))
        first[name] = [sorted(range(len(cards)), key=lambda i, q=q, vs=vs: -cosine(q, vs[i])) for q in qs]
        keep(name, "embedder", model, first[name], ms)
        if name == "bge-small":
            shelf = Shelf(cards, vs)
            first["both"] = [shelf.order(q["text"], "both", v) for q, v in zip(asked, qs, strict=True)]
        del m

    for name, model in READERS.items():
        if not want(name):
            continue
        m = TextCrossEncoder(model)
        for start in ("bge-small", "both"):
            def read_again(m: Any = m, start: str = start) -> list[list[int]]:
                done = []
                for q, order in zip(asked, first[start], strict=True):
                    s = list(m.rerank(q["text"], [texts[i] for i in order[:DEPTH]]))
                    done.append([order[i] for i in sorted(range(DEPTH), key=lambda i, s=s: -s[i])])
                return done

            orders, ms = clock(read_again, len(asked))
            keep(f"{name} after {start}", "second reader", model, orders, ms)
        del m
    save(RESULTS / "contenders.json", sorted(out.values(), key=lambda x: (x["kind"], x["name"])))


if __name__ == "__main__":
    main()

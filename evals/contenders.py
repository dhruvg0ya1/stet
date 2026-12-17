"""Would a bigger search model be worth its size?

Every contender puts the same cards in order for the same searches. There are two kinds. An embedder turns the card and the search into
vectors, and its ranking is joined with the one by words, as the desk does it. A second reader takes the ten best cards of the desk's own
search and reads each one next to what was asked, which is slower. The larger ones do not fit on a small laptop, so this runs on a free
GitHub machine.

Only the order of the cards is kept. The figures are worked out from that by evals/retrieval.py, with none of these models at hand.

    python evals/contenders.py [--only minilm]
"""

from __future__ import annotations

import argparse
import time
from typing import Any

from common import RESULTS, read, save
from retrieval import SETS

from stet.shelf import ASK, Shelf, load

DEPTH = 10
EMBED = {
    "bge-small": ("BAAI/bge-small-en-v1.5", ASK, ""),
    "bge-base": ("BAAI/bge-base-en-v1.5", ASK, ""),
    "bge-large": ("BAAI/bge-large-en-v1.5", ASK, ""),
    "nomic": ("nomic-ai/nomic-embed-text-v1.5", "search_query: ", "search_document: "),
}
READERS = {"minilm": "Xenova/ms-marco-MiniLM-L-6-v2", "bge-reader": "BAAI/bge-reranker-base", "jina-turbo": "jinaai/jina-reranker-v1-turbo-en"}


def main() -> None:
    from fastembed import TextEmbedding
    from fastembed.rerank.cross_encoder import TextCrossEncoder

    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=[])
    a = ap.parse_args()
    want = lambda k: not a.only or k in a.only  # noqa: E731
    cards = load()
    texts = [c.text for c in cards]
    asked = {label: qs for label, file, _ in SETS if (qs := read(RESULTS / file))}
    total = sum(len(qs) for qs in asked.values())
    out: dict[str, Any] = {x["name"]: x for x in read(RESULTS / "contenders.json")}
    desk: dict[str, list[list[int]]] = {}

    def keep(name: str, kind: str, model: str, orders: dict[str, list[list[int]]], seconds: float) -> None:
        out[name] = {"name": name, "kind": kind, "model": model, "ms": round(1000 * seconds / total, 1), "top": {k: [[cards[i].id for i in o[:DEPTH]] for o in v] for k, v in orders.items()}}
        right = {k: sum(o[0] == q["card"] for o, q in zip(v, asked[k], strict=True)) for k, v in out[name]["top"].items()}
        print(f"{name:12} first place {right}, {out[name]['ms']} ms a search", flush=True)

    for name, (model, ask, doc) in EMBED.items():
        if not want(name) and name != "bge-small":
            continue
        m = TextEmbedding(model)
        shelf = Shelf(cards, [v.tolist() for v in m.embed([doc + t for t in texts])])
        began = time.perf_counter()
        orders = {k: [shelf.order(q["text"], "both", next(iter(m.embed([ask + q["text"]]))).tolist()) for q in qs] for k, qs in asked.items()}
        keep(name, "embedder", model, orders, time.perf_counter() - began)
        desk = desk or orders
        del m

    for name, model in READERS.items():
        if not want(name):
            continue
        m = TextCrossEncoder(model)
        began = time.perf_counter()
        orders = {}
        for k, qs in asked.items():
            orders[k] = []
            for q, first in zip(qs, desk[k], strict=True):
                s = list(m.rerank(q["text"], [texts[i] for i in first[:DEPTH]]))
                orders[k].append([first[i] for i in sorted(range(DEPTH), key=lambda i, s=s: -s[i])])
        keep(name, "second reader", model, orders, time.perf_counter() - began)
        del m
    save(RESULTS / "contenders.json", sorted(out.values(), key=lambda x: (x["kind"], x["name"])))


if __name__ == "__main__":
    main()

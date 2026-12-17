"""Does the shelf hand over the right card?

Two searches are written for every card by a model that is told not to borrow the card's words: a student's doubt and an exam
question that needs it. Then every way of searching is compared on the same list, with the bigger models from evals/contenders.py.

    python evals/retrieval.py queries [--live]
    python evals/retrieval.py embed              makes the vectors (needs fastembed)
    python evals/retrieval.py run
"""

from __future__ import annotations

import argparse
import json
import math
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

from common import BANK, RESULTS, ROOT, read, save, share
from faults import tape

from stet.clones import Bank, cosine, mask, overlap, shingles
from stet.desk import S, arr, obj, render
from stet.llm import plain
from stet.question import fill, values
from stet.shelf import Shelf, load

ASKS = obj({"cards": arr({"id": S, "doubt": S, "problem": S})})
NAMES = obj({"cards": arr({"id": S, "also": {"type": "array", "items": S}})})
VECTORS = ROOT / "shelf" / "vectors.json"
# The first set showed what was wrong with the cards. The fresh one was written after they were mended, by another lab's model.
SETS = (("first", "queries.json", "query-vectors.json"), ("fresh", "queries-fresh.json", "query-vectors-fresh.json"))
WAYS = ("words", "meaning", "both")
USED = "meaning"  # the one the desk uses


def queries(live: bool) -> None:
    cards = load()
    model = tape("claude-haiku-5-5", live)
    jobs = [cards[i : i + 15] for i in range(0, len(cards), 15)]

    def one(group: list[Any]) -> list[dict[str, str]]:
        r = model.ask(render("ask_cards.md", cards="\n".join(f"[{c.id}] {c.title}. {c.says}" for c in group)), ASKS, "You write realistic searches.")
        return plain(r.data)["cards"]

    with ThreadPoolExecutor(4) as ex:
        rows = [x for part in ex.map(one, jobs) for x in part]
    known = {c.id for c in cards}
    out = [{"card": r["id"], "kind": k, "text": r[k]} for r in rows if r["id"] in known for k in ("doubt", "problem")]
    save(RESULTS / "queries.json", out)
    print(len(out), "searches for", len({r["card"] for r in out}), "cards")


def names(live: bool) -> None:
    """Other names for every card, written by a model that has seen the cards and none of the searches."""
    path = ROOT / "shelf" / "cards.json"
    rows = read(path)
    model = tape("claude-sonnet-5-5", live)
    jobs = [rows[i : i + 15] for i in range(0, len(rows), 15)]

    def one(group: list[dict[str, Any]]) -> list[dict[str, Any]]:
        r = model.ask(render("card_names.md", cards="\n".join(f"[{c['id']}] {c['title']}. {c['says']}" for c in group)), NAMES, "You know how students talk about maths.")
        return plain(r.data)["cards"]

    with ThreadPoolExecutor(4) as ex:
        got = {x["id"]: x["also"] for part in ex.map(one, jobs) for x in part}
    for c in rows:
        c["also"] = [" ".join(a.split()) for a in got.get(c["id"], []) if a.strip()][:8]
    save(path, rows)
    print(sum(bool(c["also"]) for c in rows), "of", len(rows), "cards have other names,", sum(len(c["also"]) for c in rows), "in all")


def pack(path: Path, data: Any) -> None:
    """Vectors on one line each, so the files stay small."""
    path.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")


def bare(cards: list[Any]) -> list[Any]:
    """The cards as they were before they had other names."""
    return [replace(c, also=()) for c in cards]


def embed() -> None:
    from stet.shelf import ASK, FastEmbed

    e = FastEmbed()
    short = lambda vs: [[round(x, 3) for x in v] for v in vs]  # noqa: E731
    cards = load()
    ids = [c.id for c in cards]
    pack(VECTORS, {"model": "BAAI/bge-small-en-v1.5", "cards": dict(zip(ids, short(e.embed([c.text for c in cards])), strict=True))})
    pack(RESULTS / "card-vectors-plain.json", dict(zip(ids, short(e.embed([c.text for c in bare(cards)])), strict=True)))
    for _, asked, vectors in SETS:
        if qs := read(RESULTS / asked):
            pack(RESULTS / vectors, short(e.embed([ASK + q["text"] for q in qs])))
    qa = read(BANK / "qa.json")
    masked = dict(zip([q["id"] for q in qa], short(e.embed([mask(q["stem"]) for q in qa])), strict=True))
    alt = [r for r in read(RESULTS / "altered.json") if any(q["id"] == r["id"] for q in qa)]
    raw = {q["id"]: fill(q["stem"], values(q)) for q in qa}
    raw_v = dict(zip(raw, short(e.embed(list(raw.values()))), strict=True))
    pack(BANK / "vectors.json", raw_v)
    pack(
        RESULTS / "clone-vectors.json",
        {
            "bank_masked": masked, "bank_raw": raw_v,
            "reworded": dict(zip([r["id"] for r in alt], short(e.embed([mask(r["reworded"]) for r in alt])), strict=True)), "reworded_raw": dict(zip([r["id"] for r in alt], short(e.embed([r["reworded"] for r in alt])), strict=True)),
            "retold": dict(zip([r["id"] for r in alt], short(e.embed([mask(r["retold"]["stem"]) for r in alt])), strict=True)), "retold_raw": dict(zip([r["id"] for r in alt], short(e.embed([r["retold"]["stem"] for r in alt])), strict=True)),
        },
    )  # fmt: skip
    print("vectors made")


def score(ranks: list[int]) -> dict[str, Any]:
    """Ranks count from 1. Only the first ten places are looked at, for every way of searching alike."""
    n = len(ranks)
    top = lambda k: share(sum(r <= k for r in ranks), n)  # noqa: E731
    return {"n": n, "at1": top(1), "at3": top(3), "at4": top(4), "at5": top(5), "mrr": round(sum(1 / r for r in ranks if r <= 10) / n, 4), "ndcg5": round(sum(1 / math.log2(r + 1) for r in ranks if r <= 5) / n, 4)}


def rated(qs: list[dict[str, str]], ranks: list[int]) -> dict[str, Any]:
    return {"all": score(ranks), **{k: score([r for r, q in zip(ranks, qs, strict=True) if q["kind"] == k]) for k in ("doubt", "problem")}}


def line(name: str, s: dict[str, Any]) -> None:
    print(f"{name:44} R@1 {s['at1']['share']:.3f}  R@3 {s['at3']['share']:.3f}  R@5 {s['at5']['share']:.3f}  MRR {s['mrr']:.3f}  nDCG@5 {s['ndcg5']:.3f}")


def searches() -> dict[str, Any]:
    """Every way of searching, on both sets of searches, with the cards as they were and as they are."""
    cards = load()
    now, then = read(VECTORS)["cards"], read(RESULTS / "card-vectors-plain.json")
    shelves = {"plain": Shelf(bare(cards), [then[c.id] for c in cards]), "named": Shelf(cards, [now[c.id] for c in cards])}
    at = {c.id: i for i, c in enumerate(cards)}
    out: dict[str, Any] = {"cards": len(cards), "names": sum(len(c.also) for c in cards), "sets": {}}
    best: dict[str, list[int]] = {}
    lists: list[dict[str, Any]] = []
    for label, asked, vectors in SETS:
        qs, qv = read(RESULTS / asked), read(RESULTS / vectors)
        if not qs:
            continue
        table: dict[str, Any] = {}
        kept: dict[tuple[str, str], tuple[list[list[int]], list[int]]] = {}
        for text, shelf in shelves.items():
            table[text] = {}
            for how in WAYS:
                orders = [shelf.order(q["text"], how, v) for q, v in zip(qs, qv, strict=True)]
                ranks = [o.index(at[q["card"]]) + 1 for o, q in zip(orders, qs, strict=True)]
                kept[text, how] = orders, ranks
                table[text][how] = rated(qs, ranks)
                line(f"{label}, {text}, {how}", table[text][how]["all"])
                if (text, how) == ("named", USED):
                    best[label] = ranks
                    table["misses"] = [{"asked": q["text"], "wanted": q["card"], "rank": r, "got": [cards[i].id for i in o[:3]]} for q, r, o in zip(qs, ranks, orders, strict=True) if r > 5]
        # what the desk did with each search before and after, so that every hit and every miss can be looked at
        (o1, r1), (o2, r2) = kept["plain", USED], kept["named", USED]
        lists += [{"set": label, "kind": q["kind"], "asked": q["text"], "wanted": q["card"], "was": a, "now": b, "before": [cards[i].id for i in x[:5]], "after": [cards[i].id for i in y[:5]]} for q, a, b, x, y in zip(qs, r1, r2, o1, o2, strict=True)]
        out["sets"][label] = {"n": len(qs), "by": qs[0].get("by", "claude-haiku-5-5"), **table}
    save(RESULTS / "search-lists.json", lists)
    out["contenders"] = []
    for x in read(RESULTS / "contenders.json"):
        row = {k: x[k] for k in ("name", "kind", "model", "ms")}
        for label, asked, _ in SETS:
            if label in x["top"] and label in best:
                qs = read(RESULTS / asked)
                ranks = [top.index(q["card"]) + 1 if q["card"] in top else 99 for q, top in zip(qs, x["top"][label], strict=True)]
                base = [r if r <= 10 else 99 for r in best[label]]
                row[label] = {**rated(qs, ranks), "better": sum(r < b for r, b in zip(ranks, base, strict=True)), "worse": sum(r > b for r, b in zip(ranks, base, strict=True))}
                line(f"{label}, {x['name']} ({x['ms']:.0f} ms)", row[label]["all"])
        out["contenders"].append(row)
    return out


def auc(pos: list[float], neg: list[float]) -> float:
    wins = sum((p > q) + 0.5 * (p == q) for p in pos for q in neg)
    return round(wins / (len(pos) * len(neg)), 4) if pos and neg else 0.0


def run() -> None:
    found = searches()
    # repeats: for each planted copy, does each layer put the original first, and how well does its score separate copies from strangers?
    qa = [q for q in read(BANK / "qa.json")]
    cv, alt = read(RESULTS / "clone-vectors.json"), {r["id"]: r for r in read(RESULTS / "altered.json")}
    beh = {q["id"]: Bank.entry(q).behaviour for q in qa}
    stems = {q["id"]: shingles(q["stem"]) for q in qa}
    clones: dict[str, Any] = {}
    for kind in ("reworded", "retold"):
        ids = [q["id"] for q in qa if q["id"] in alt and (kind == "reworded" or {x["name"] for x in alt[q["id"]]["retold"]["values"]} == set(q["params"]))]
        text = {i: alt[i]["reworded"] if kind == "reworded" else alt[i]["retold"]["stem"] for i in ids}
        layers = {
            "words": lambda i, j, t=text: overlap(shingles(t[i]), stems[j]), "meaning_raw": lambda i, j, k=kind: cosine(cv[f"{k}_raw"][i], cv["bank_raw"][j]),
            "meaning": lambda i, j, k=kind: cosine(cv[k][i], cv["bank_masked"][j]), "behaviour": lambda i, j: 1.0 if beh[i] and beh[i] & beh[j] else 0.0,
        }  # fmt: skip
        clones[kind] = {}
        hit: dict[str, dict[str, bool]] = {}
        for name, f in layers.items():
            own = {i: f(i, i) for i in ids}
            rest = {i: [f(i, q["id"]) for q in qa if q["id"] != i] for i in ids}
            # A new question is compared with the whole bank, so what matters is its closest stranger.
            closest = sorted(max(r) for r in rest.values())
            cut = closest[int(0.95 * len(closest))]
            hit[name] = {i: own[i] > cut or (name == "behaviour" and own[i] == 1.0) for i in ids}
            clones[kind][name] = {"first": share(sum(own[i] > max(rest[i]) for i in ids), len(ids)), "auc": auc(list(own.values()), [x for r in rest.values() for x in r]), "caught": share(sum(hit[name].values()), len(ids)), "cut": round(cut, 4)}
            c = clones[kind][name]
            print(f"{kind:9} {name:12} first {c['first']['share']:.2f}  auc {c['auc']:.3f}  caught {c['caught']['share']:.2f} with 5% of new questions stopped by mistake (cut {c['cut']})")
        both = sum(hit["meaning_raw"][i] or hit["behaviour"][i] for i in ids)
        clones[kind]["together"] = {"caught": share(both, len(ids))}
        print(f"{kind:9} meaning or behaviour: {both}/{len(ids)}")
    save(RESULTS / "retrieval.json", {**found, "clones": clones})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["queries", "names", "embed", "run"])
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    {"queries": lambda: queries(a.live), "names": lambda: names(a.live), "embed": embed, "run": run}[a.what]()

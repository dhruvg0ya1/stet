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
VECTORS = ROOT / "shelf" / "vectors.json"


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


def pack(path: Path, data: Any) -> None:
    """Vectors on one line each, so the files stay small."""
    path.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")


def embed() -> None:
    from stet.shelf import ASK, FastEmbed

    e = FastEmbed()
    short = lambda vs: [[round(x, 3) for x in v] for v in vs]  # noqa: E731
    cards = load()
    qs = read(RESULTS / "queries.json")
    pack(VECTORS, {"model": "BAAI/bge-small-en-v1.5", "cards": dict(zip([c.id for c in cards], short(e.embed([c.text for c in cards])), strict=True))})
    pack(RESULTS / "query-vectors.json", short(e.embed([ASK + q["text"] for q in qs])))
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


def contenders(qs: list[dict[str, str]], base: list[int]) -> list[dict[str, Any]]:
    """The bigger models, each with the number of searches where it did better or worse than the one in use."""
    out = []
    for x in read(RESULTS / "contenders.json"):
        ranks = [top.index(q["card"]) + 1 if q["card"] in top else 99 for q, top in zip(qs, x["top"], strict=True)]
        split = {k: score([r for r, q in zip(ranks, qs, strict=True) if q["kind"] == k]) for k in ("doubt", "problem")}
        out.append({**{k: x[k] for k in ("name", "kind", "model", "ms")}, "all": score(ranks), **split, "better": sum(r < b for r, b in zip(ranks, base, strict=True)), "worse": sum(r > b for r, b in zip(ranks, base, strict=True)), "first_gained": sum(r == 1 < b for r, b in zip(ranks, base, strict=True)), "first_lost": sum(b == 1 < r for r, b in zip(ranks, base, strict=True))})
        a = out[-1]["all"]
        print(f"{x['name']:28} R@1 {a['at1']['share']:.2f}  R@3 {a['at3']['share']:.2f}  R@5 {a['at5']['share']:.2f}  MRR {a['mrr']:.2f}  nDCG@5 {a['ndcg5']:.2f}  better {out[-1]['better']} worse {out[-1]['worse']}  {x['ms']} ms")
    return out


def auc(pos: list[float], neg: list[float]) -> float:
    wins = sum((p > q) + 0.5 * (p == q) for p in pos for q in neg)
    return round(wins / (len(pos) * len(neg)), 4) if pos and neg else 0.0


def run() -> None:
    cards = load()
    v = read(VECTORS)["cards"]
    shelf = Shelf(cards, [v[c.id] for c in cards])
    at = {c.id: i for i, c in enumerate(cards)}
    qs, qv = read(RESULTS / "queries.json"), read(RESULTS / "query-vectors.json")
    table: dict[str, Any] = {}
    misses, in_use = [], []
    for how in ("words", "meaning", "both"):
        ranks: dict[str, list[int]] = {"doubt": [], "problem": []}
        for q, vec in zip(qs, qv, strict=True):
            order = shelf.order(q["text"], how, vec)
            r = order.index(at[q["card"]]) + 1
            ranks[q["kind"]].append(r)
            if how == "meaning":
                in_use.append(r if r <= 10 else 99)
            if how == "meaning" and r > 5:
                misses.append({"asked": q["text"], "wanted": q["card"], "rank": r, "got": [cards[i].id for i in order[:3]]})
        table[how] = {"all": score(ranks["doubt"] + ranks["problem"]), "doubt": score(ranks["doubt"]), "problem": score(ranks["problem"])}
        a = table[how]["all"]
        print(f"{how:8} R@1 {a['at1']['share']:.2f}  R@3 {a['at3']['share']:.2f}  R@5 {a['at5']['share']:.2f}  MRR {a['mrr']:.2f}  nDCG@5 {a['ndcg5']:.2f}")
    bigger = contenders(qs, in_use)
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
    save(RESULTS / "retrieval.json", {"shelf": table, "contenders": bigger, "cards": len(cards), "misses": misses[:12], "missed": len(misses), "clones": clones})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["queries", "embed", "run"])
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    {"queries": lambda: queries(a.live), "embed": embed, "run": run}[a.what]()

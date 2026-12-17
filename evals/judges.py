"""Four runs that need a model's opinion.

    python evals/judges.py alone [--live]         the writer marks its own work, good and spoiled
    python evals/judges.py explanations [--live]  solutions scored on the rubric, next to thinned-out copies of themselves
    python evals/judges.py pairs [--live]         old and new solutions side by side, for a judge that had no part in either
    python evals/judges.py audit [--live]         a public question bank, checked the same way
"""

from __future__ import annotations

import argparse
import copy
import json
import random
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from common import BANK, RESULTS, read, save, share
from faults import maths_faults, tape

from stet.audit import mark
from stet.desk import S, obj, render
from stet.llm import plain
from stet.question import LABELS, printed

FIT = obj({"fit": {"type": "boolean"}, "problem": S})
SCORE = obj({"score": {"type": "integer"}, "why": S})


def sheet(q: dict[str, Any]) -> tuple[str, str, str]:
    p = printed(q)
    text = p["stem"] + "".join(f"\n{LABELS[i]}. {o['text']}" for i, o in enumerate(p.get("options") or []))
    sol = p["solution"]
    steps = "\n".join(f"{n}. {s['say']} {s.get('tex') or ''}" for n, s in enumerate(sol["steps"], 1))
    return text, str(q.get("key") or p["answer_text"]), "\n".join(x for x in (sol.get("idea"), steps, sol.get("remember")) if x)


def alone(live: bool) -> None:
    """The same spoiled copies the boxes were given, but the model only has its own judgement."""
    model = tape("claude-sonnet-5-5", live)
    kinds = ("wrong-key", "no-right-option", "two-right", "edited-number", "bad-line", "loosened")
    pool: dict[str, list[tuple[str, dict[str, Any]]]] = {k: [] for k in kinds}
    qa = read(BANK / "qa.json")
    for q in qa:
        for fault, spoiled, _ in maths_faults(q):
            if fault in pool:
                pool[fault].append((q["id"], spoiled))
    for r in read(RESULTS / "altered.json"):
        q = next((x for x in qa if x["id"] == r["id"]), None)
        if q and r["loosened"]["stem"].strip():
            pool["loosened"].append((q["id"], {**q, "stem": r["loosened"]["stem"]}))
    rng = random.Random(5)
    jobs = [(k, i, q) for k in kinds for i, q in (pool[k] if k == "loosened" else rng.sample(pool[k], min(20, len(pool[k]))))] + [("clean", q["id"], q) for q in qa]

    def one(job: tuple[str, str, dict[str, Any]]) -> dict[str, Any] | None:
        kind, qid, q = job
        try:
            text, key, sol = sheet(q)
            r = model.ask(render("judge_alone.md", question=text, key=key, solution=sol), FIT, "You review exam questions before they are published.")
        except Exception as e:  # noqa: BLE001
            print(qid, kind, type(e).__name__, str(e)[:100])
            return None
        return {"fault": kind, "id": qid, **plain(r.data)}

    with ThreadPoolExecutor(5) as ex:
        rows = [r for r in ex.map(one, jobs) if r]
    ours = {(r["fault"], r["id"]): r["caught"] for r in read(RESULTS / "faults-rows.json")}
    bad = [r for r in rows if r["fault"] != "clean"]
    good = [r for r in rows if r["fault"] == "clean"]
    stands = {q["id"]: q["verdict"] == "stands" for q in qa}
    out = {
        "n": len(bad), "alone": share(sum(not r["fit"] for r in bad), len(bad)), "stet": share(sum(ours.get((r["fault"], r["id"]), False) for r in bad), len(bad)),
        "clean": {"n": len(good)}, "cleanAlone": share(sum(not r["fit"] for r in good), len(good)), "cleanStet": share(sum(not stands[r["id"]] for r in good), len(good)),
        "by": {k: share(sum(not r["fit"] for r in bad if r["fault"] == k), sum(r["fault"] == k for r in bad)) for k in kinds}, "rows": rows,
    }  # fmt: skip
    save(RESULTS / "baseline.json", out)
    print({k: v for k, v in out.items() if k != "rows"})


def thin(q: dict[str, Any]) -> dict[str, Any]:
    """The same solution with the teaching taken out: no idea, no reasons, only the lines of maths."""
    c = copy.deepcopy(q)
    c["solution"].update(idea="", remember="", shortcut="")
    c["solution"]["steps"] = [{**s, "say": "Then:" if s.get("tex") else s["say"]} for s in c["solution"]["steps"] if s.get("tex")] + [{"say": "The answer is [[answer]].", "tex": ""}]
    return c


def explanations(live: bool) -> None:
    model = tape("claude-sonnet-5-5", live)
    qa = read(BANK / "qa.json")
    pick = random.Random(9).sample(qa, min(30, len(qa)))

    def one(job: tuple[str, dict[str, Any]]) -> dict[str, Any] | None:
        kind, q = job
        text, _, sol = sheet(q)
        try:
            r = model.ask(render("judge_explanation.md", question=text, solution=sol), SCORE, "You coach students for the CAT and you are hard to please.")
        except Exception as e:  # noqa: BLE001
            print(q["id"], type(e).__name__)
            return None
        return {"id": q["id"], "kind": kind, **plain(r.data)}

    with ThreadPoolExecutor(5) as ex:
        rows = [r for r in ex.map(one, [("full", q) for q in pick] + [("thin", thin(q)) for q in pick]) if r]
    full, bare = ({r["id"]: r["score"] for r in rows if r["kind"] == k} for k in ("full", "thin"))
    both = [i for i in full if i in bare]
    out = {
        "n": len(both), "full": {s: sum(full[i] == s for i in both) for s in range(5)}, "thin": {s: sum(bare[i] == s for i in both) for s in range(5)},
        "mean_full": round(sum(full[i] for i in both) / len(both), 2), "mean_thin": round(sum(bare[i] for i in both) / len(both), 2),
        "told_apart": share(sum(full[i] > bare[i] for i in both), len(both)), "below_three": [{"id": r["id"], "score": r["score"], "why": r["why"]} for r in rows if r["kind"] == "full" and r["score"] < 3], "rows": rows,
    }  # fmt: skip
    save(RESULTS / "explanations.json", out)
    print({k: v for k, v in out.items() if k != "rows"})


PAIR = obj({"better": S, "why": S})


def pairs(live: bool) -> None:
    """Old solution against new, for the ones the coach sent back. The judge is a model that had no part in it, and it sees each pair
    both ways round, so a liking for whatever comes first cancels out."""
    model = tape("claude-haiku-5-5", live)
    qa = {q["id"]: q for q in read(BANK / "qa.json")}
    old = {r["id"]: r["old"] for r in read(RESULTS / "coach.json") if r.get("old")}

    def one(job: tuple[str, bool]) -> dict[str, Any] | None:
        qid, flipped = job
        q = qa[qid]
        text, _, new = sheet(q)
        was = sheet({**q, "solution": old[qid]})[2]
        a, b = (new, was) if flipped else (was, new)
        try:
            d = plain(model.ask(render("judge_pair.md", question=text, one=a, two=b), PAIR, "You coach students for the CAT.").data)
        except Exception as e:  # noqa: BLE001
            print(qid, type(e).__name__)
            return None
        pick = d["better"].strip().lower()
        return {"id": qid, "new_first": flipped, "better": "same" if pick not in ("one", "two") else "new" if (pick == "one") == flipped else "old", "why": d["why"]}

    with ThreadPoolExecutor(5) as ex:
        rows = [r for r in ex.map(one, [(i, f) for i in sorted(old) for f in (False, True)]) if r]
    n = {k: sum(r["better"] == k for r in rows) for k in ("new", "old", "same")}
    both = {i: {r["better"] for r in rows if r["id"] == i} for i in old}
    out = {"questions": len(old), "readings": len(rows), **n, "clearly_new": sum(v == {"new"} for v in both.values()), "clearly_old": sum(v == {"old"} for v in both.values()), "rows": rows}
    save(RESULTS / "pairs.json", out)
    print({k: v for k, v in out.items() if k != "rows"})


def audit(live: bool, n: int = 100) -> None:
    """AQuA-RAT, the test split: 254 questions with keys, Apache 2.0."""
    path = RESULTS / "aqua-sample.json"
    items = read(path)
    if not items:
        url = "https://datasets-server.huggingface.co/rows?dataset=deepmind%2Faqua_rat&config=raw&split=test&offset={}&length=100"
        rows = []
        for at in (0, 100, 200):
            with urllib.request.urlopen(url.format(at), timeout=60) as r:
                rows += json.loads(r.read())["rows"]
        chosen = sorted(random.Random(3).sample(range(len(rows)), n))
        items = [{"id": f"aqua-test-{rows[i]['row_idx']}", "question": rows[i]["row"]["question"], "options": rows[i]["row"]["options"], "key": rows[i]["row"]["correct"]} for i in chosen]
        save(path, items)
    models = [tape("claude-sonnet-5-5", live), tape("claude-haiku-5-5", live)]
    with ThreadPoolExecutor(5) as ex:
        rows = list(ex.map(lambda x: mark(x, models), items))
    flagged = [r for r in rows if r["verdict"] != "sound"]
    save(RESULTS / "aqua-rows.json", rows)
    print({v: sum(r["verdict"] == v for r in rows) for v in ("sound", "look", "faulty")}, "of", len(rows))
    for r in flagged:
        if r["verdict"] == "faulty":
            x = next(i for i in items if i["id"] == r["id"])
            print("-", r["id"], x["question"][:160], x["options"], "key", x["key"], "|", [(y.get("option"), y.get("state"), y.get("why", "")[:120], y.get("proof")) for y in r["reads"]])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["alone", "explanations", "pairs", "audit"])
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    {"alone": alone, "explanations": explanations, "pairs": pairs, "audit": audit}[a.what](a.live)

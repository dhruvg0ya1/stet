"""Pulls the separate results together: accuracy, level and cost. Asks no model anything.

python evals/summary.py
"""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from typing import Any

from common import BANK, RESULTS, ROOT, exam_items, kappa, read, save, share, spearman, stamp

NAMES = {"gpt-oss:20b": "GPT-OSS 20B, thinking", "qwen3.5:9b": "Qwen 3.5 9B, thinking", "gemma4:e4b": "Gemma 4 E4B", "qwen3.5:2b": "Qwen 3.5 2B, three tries"}
SMALL = ("qwen3.5:2b", "gemma4:e4b")  # weak enough to fail often, which is what makes them useful for the level
RUPEES = 95  # to the dollar, December 2026


def every() -> list[dict[str, Any]]:
    """All questions, flat, with the level that was asked for."""
    out = [{**q, "asked": q["lod"], "section": "QA"} for q in read(BANK / "qa.json")]
    for s in [*read(BANK / "dilr.json"), *read(BANK / "varc.json")]:
        out += [{**q, "asked": q["lod"], "section": s["section"]} for q in s["questions"]]
    return out + [{**q, "asked": q["lod"]} for q in read(BANK / "verbal.json")]


def accuracy(panel: list[dict[str, Any]], bank: list[dict[str, Any]], paper: int) -> dict[str, Any]:
    """How often each outside model reached the key. An answer cut off before it was finished says nothing either way, so it is counted
    apart. A model that has not yet been asked the whole paper is left out."""
    keep = {q["id"]: q for q in bank if q["verdict"] != "struck"}
    models = []
    for m, name in NAMES.items():
        rows = [r for r in panel if r["model"] == m and r["id"] in keep]
        done = [r for r in rows if r["right"] or (r["answer"] and r.get("stopped") != "length" and not r.get("error"))]
        if not done or len({r["id"] for r in rows}) < paper:
            continue
        by: dict[str, list[bool]] = defaultdict(list)
        for r in done:
            by[keep[r["id"]]["section"]].append(bool(r["right"]))
            by["all"].append(bool(r["right"]))
        wrong = sorted({r["id"] for r in done if not r["right"]})
        models.append({"id": m, "name": name, **{k: share(sum(v), len(v)) for k, v in by.items()}, "unfinished": len(rows) - len(done), "asked": len(rows), "wrong": wrong})
    models.sort(key=lambda m: -m["all"]["k"] / (3 if m["id"] == "qwen3.5:2b" else 1))
    return {"models": models, "best": models[0]["id"] if models else None}


def level(panel: list[dict[str, Any]], bank: list[dict[str, Any]]) -> dict[str, Any]:
    """How the asked level, the readers' ratings and the small models' success line up. A small model that runs out of room has not solved it."""
    rows = [q for q in bank if (q.get("evidence") or {}).get("level", {}).get("rated")]
    asked, rated = [q["asked"] for q in rows], [q["evidence"]["level"]["rated"] for q in rows]
    table = [[sum(a == x and r == y for a, r in zip(asked, rated, strict=True)) for y in (1, 2, 3)] for x in (1, 2, 3)]
    weak: dict[str, list[bool]] = defaultdict(list)
    for r in panel:
        if r["model"] in SMALL and not r.get("error"):
            weak[r["id"]].append(bool(r["right"]))
    both = [q for q in rows if len(weak.get(q["id"], [])) >= 3]
    solved = {q["id"]: sum(weak[q["id"]]) / len(weak[q["id"]]) for q in both}
    by_asked = {x: [solved[q["id"]] for q in both if q["asked"] == x] for x in (1, 2, 3)}
    by_rated = {x: [solved[q["id"]] for q in both if q["evidence"]["level"]["rated"] == x] for x in (1, 2, 3)}
    mean = lambda v: round(statistics.mean(v), 3) if v else None  # noqa: E731
    return {
        "n": len(rows), "same": share(sum(a == r for a, r in zip(asked, rated, strict=True)), len(rows)), "within_one": share(sum(abs(a - r) <= 1 for a, r in zip(asked, rated, strict=True)), len(rows)),
        "lower_n": sum(r < a for a, r in zip(asked, rated, strict=True)), "higher_n": sum(r > a for a, r in zip(asked, rated, strict=True)), "kappa": kappa(asked, rated), "table": table,
        "solved_by_asked": {x: {"share": mean(v), "n": len(v)} for x, v in by_asked.items()}, "solved_by_rated": {x: {"share": mean(v), "n": len(v)} for x, v in by_rated.items()},
        "rho_asked": spearman([-solved[q["id"]] for q in both], [q["asked"] for q in both]) if len(both) > 5 else None,
        "rho_rated": spearman([-solved[q["id"]] for q in both], [q["evidence"]["level"]["rated"] for q in both]) if len(both) > 5 else None, "panel_n": len(both),
    }  # fmt: skip


def coaching() -> float:
    """What reading and rewriting the solutions added to each Quant question."""
    rows = [json.loads(x) for f in (ROOT / "runs").glob("*.jsonl") for x in f.read_text(encoding="utf-8").splitlines()]
    again = [r["usd"] for r in rows if "more" in r["data"]]
    scores = [r["usd"] for r in rows if set(r["data"]) == {"score", "why"}]
    coached = read(RESULTS / "coach.json")
    return (sum(again) + statistics.mean(scores) * (len(coached) + len(again))) / len(coached) if coached and scores else 0.0


def cost(bank: list[dict[str, Any]]) -> dict[str, Any]:
    qa = read(BANK / "qa.json")
    sets, texts = read(BANK / "dilr.json"), read(BANK / "varc.json")
    extra = coaching()
    usd = [q["made"]["usd"] + extra for q in qa]
    secs = [q["made"]["s"] for q in qa]
    per_set = sum(s["made"]["usd"] for s in sets) / max(1, sum(len(s["questions"]) for s in sets))
    per_rc = sum(s["made"]["usd"] for s in texts) / max(1, sum(len(s["questions"]) for s in texts))
    return {
        "qa_usd": round(statistics.mean(usd), 4), "coach_usd": round(extra, 4), "qa_rupees": round(statistics.mean(usd) * RUPEES, 1), "qa_median_s": round(statistics.median(secs)), "first_try": share(sum(q["attempts"] == 1 for q in qa), len(qa)),
        "set_usd": round(per_set, 4), "set_rupees": round(per_set * RUPEES, 1), "reading_usd": round(per_rc, 4), "reading_rupees": round(per_rc * RUPEES, 1), "tokens_out": round(statistics.mean(q["made"]["out"] for q in qa)), "rate": RUPEES,
    }  # fmt: skip


def audit_cost() -> float:
    """What the two models charged for one question of the public bank, from the tapes."""
    n = len(read(RESULTS / "aqua-sample.json"))
    usd = 0.0
    for f in (ROOT / "runs").glob("eval-*.jsonl"):
        for x in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(x)
            usd += r["usd"] if set(r["data"]) == {"answer", "option", "also", "state", "why", "proof"} else 0
    return usd / n if n else 0.0


def main() -> None:
    bank, items = every(), exam_items()
    now = {x["id"]: stamp(x) for x in items}
    panel = [r for r in read(RESULTS / "open-panel-bank.json") if now.get(r["id"]) == r.get("q")]
    out = {"questions": len(bank), "asked_of_panel": len(items), "verdicts": {v: sum(q["verdict"] == v for q in bank) for v in ("stands", "waits", "struck")}, "cost": cost(bank), "level": level(panel, bank)}
    out["cost"]["audit_usd"] = round(audit_cost(), 4)
    out["cost"]["audit_rupees"] = round(audit_cost() * RUPEES, 2)
    if panel:
        out["accuracy"] = accuracy(panel, bank, len(items))
    two = [(q.get("evidence") or {}).get("second_proof") or {} for q in bank if q["section"] == "QA"]
    out["second_proof"] = share(sum(bool(t.get("agrees") and t.get("count") == 1) for t in two), len(two))
    if third := [r for r in read(RESULTS / "outside-proofs.json") if now.get(r["id"]) == r["q"]]:
        alone = [r for r in third if r["agrees"] and r["count"] == 1]
        ran = [r for r in third if not r["problem"]]
        out["outside_proof"] = {"model": third[0]["model"], **share(len(alone), len(third)), "ran": len(ran), "other": [{"id": r["id"], "found": r["found"], "count": r["count"], "key": r["key"], "agrees": r["agrees"]} for r in ran if r not in alone]}
    keys = [q["key"] for q in bank if q.get("key")]
    out["keys"] = {x: keys.count(x) for x in "ABCD"}
    closed = [q["evidence"]["closed_book"] for q in bank if (q.get("evidence") or {}).get("closed_book")]
    out["closed_book"] = {"model": closed[0].get("model", "claude-haiku-5-5"), "n": len(closed), "right": sum(c["right"] for c in closed), "of": sum(c["of"] for c in closed), "always": sum(c["right"] == c["of"] for c in closed)}
    other = [q["evidence"]["closed_book_other"] for q in bank if (q.get("evidence") or {}).get("closed_book_other")]
    if other:
        out["closed_book"]["other"] = {"model": other[0]["model"], "right": sum(c["right"] for c in other), "of": sum(c["of"] for c in other)}
    hard = [(q.get("evidence") or {}).get("level", {}).get("rated") for q in bank if q["section"] == "QA" and q["asked"] == 3]
    out["level_three"] = {"questions": len(hard), **{f"rated_{k}": sum(r == k for r in hard) for k in (3, 2, 1)}}
    save(RESULTS / "summary.json", out)
    for k, v in out.items():
        print(k, v)


if __name__ == "__main__":
    main()

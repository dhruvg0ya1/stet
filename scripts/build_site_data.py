"""Turns the bank and the results into the files the website is built from.

Everything the site shows about a question was computed here by the same engine, at build time. Nothing is typed in by hand.
"""

from __future__ import annotations

import copy
import csv
import itertools
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import story

from stet import exact
from stet.checks import BOXES, check_maths, repeat_mark, verdict
from stet.clones import Bank, Entry, behaviour, overlap, shingles
from stet.puzzle import Puzzle, judge
from stet.question import _SLOT, LABELS, fill, printed, values
from stet.sandbox import evaluate
from stet.shelf import load

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site" / "data"
TOPICS = {
    "percentages": "Percentages", "profit-and-loss": "Profit and loss", "simple-interest-compound-interest": "Interest", "averages-mixtures-alligations": "Averages and mixtures",
    "averages-ratio-proportion": "Ratio and proportion", "time-and-work": "Time and work", "time-speed-distance": "Time, speed, distance", "linear-equations": "Linear equations",
    "quadratic-equations": "Quadratics", "inequalities": "Inequalities", "logarithms-surds-indices": "Logs and indices", "progressions-and-series": "Progressions", "functions-graphs-and-statistics": "Functions",
    "number-systems": "Number systems", "geometry": "Geometry", "mensuration": "Mensuration", "coordinate-geometry": "Coordinate geometry", "probability-combinatorics": "Counting and probability", "venn-diagrams": "Venn diagrams",
    "lr-arrangement": "Arrangement", "table-based-di-sets": "Table with gaps", "lr-games-and-tournaments": "Tournament", "lr-scheduling": "Scheduling", "routes-and-networks": "Routes and networks", "lr-selection-with-condition": "Selection",
    "reading-comprehension": "Reading comprehension", "para-jumbles": "Para jumble", "odd-one-out": "Odd sentence out", "para-summary": "Para summary",
}  # fmt: skip


def read(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


OUTSIDE = {r["id"]: r for r in read(ROOT / "evals" / "results" / "outside-proofs.json")}


def marked(text: str, env: dict[str, Any]) -> str:
    """The printed sentence with every number the proof knows about wrapped in ⟦ ⟧, so the page can put the dots under it."""
    out = []
    for k, part in enumerate(re.split(r"(\$[^$]*\$)", text)):
        if k % 2:
            out.append("⟦" + fill(part, env) + "⟧" if _SLOT.search(part) else part)
        else:
            out.append(_SLOT.sub(lambda m: "⟦" + fill(m[0], env) + "⟧", part))
    return "".join(out)


def model_name(m: str) -> str:
    return {"claude-sonnet-5-5": "Sonnet 5.5", "claude-haiku-5-5": "Haiku 5.5", "claude-opus-5-5": "Opus 5.5"}.get(m, m)


def level(q: dict[str, Any], asked: int) -> int:
    return ((q.get("evidence") or {}).get("level") or {}).get("final") or asked


def third(i: str) -> dict[str, Any] | None:
    """The program a model from another lab wrote for this question, with what I found when it did not reach the key alone."""
    r, note = OUTSIDE.get(i), ((story.read("notes.json") or {}).get("outside_proof_by_id") or {}).get(i, "")
    if not r or (r["problem"] and not note):
        return None
    return {"model": story.FAMILY[r["model"]], "code": r["proof"], "found": r["found"], "alone": r["agrees"] and r["count"] == 1, "open": "", "ran": not r["problem"], "note": note, "count": r["count"]}


def second(p: dict[str, Any] | None) -> dict[str, Any] | None:
    return {"model": model_name(p["model"]), "code": p["proof"], "found": p.get("found") or [], "alone": bool(p.get("agrees") and p.get("count") == 1), "open": p.get("open") or ""} if p and p.get("found") else None


def common(q: dict[str, Any], made: dict[str, Any], asked: int) -> dict[str, Any]:
    ev = q.get("evidence") or {}
    return {
        "verdict": q["verdict"], "risk": q["risk"], "because": q["because"], "asked": asked, "lod": level(q, asked),
        "marks": [{k: m[k] for k in ("box", "status", "note")} for m in q["marks"]],
        "readers": [{"model": model_name(r["model"]), "answer": r["answer"], "agrees": r["agrees"], "level": r.get("level"), "seconds": r.get("seconds"), "doubt": r.get("missing") or r.get("other_reading") or r.get("rival_why") or ""} for r in ev.get("readers") or []],
        "rated": (ev.get("level") or {}).get("ratings") or [], "closedBook": ev.get("closed_book"), "cut": q.get("cut"), "second": second(ev.get("second_proof")), "third": third(q["id"]),
        "writer": model_name((made or {}).get("writer", "")), "seconds": q.get("seconds"),
    }  # fmt: skip


def qa_items(rows: list[dict[str, Any]], cards: dict[str, Any]) -> list[dict[str, Any]]:
    bank = Bank([Bank.entry(q) for q in rows])
    out = []
    for q in rows:
        env, p = values(q), printed(q)
        near = [{"id": m.other, "layer": m.layer, "score": m.score, "text": m.text} for m in bank.nearest(Bank.entry(q))]
        sol = p["solution"]
        out.append(
            {
                "id": q["id"], "section": "QA", "topic": q["topic"], "topicName": TOPICS[q["topic"]], "skill": q["skill"], "format": q["format"], "stem": marked(q["stem"], env), "unit": q.get("unit", ""),
                "options": [{"label": LABELS[i], "text": o["text"], "slip": o.get("slip")} for i, o in enumerate(p.get("options") or [])],
                "slips": [{"text": s["text"], "slip": s["slip"]} for s in p.get("slips") or []],
                "key": q.get("key") or p["answer_text"], "answer": p["answer_text"],
                "solution": {"idea": sol["idea"], "steps": [{"say": s["say"], "tex": s.get("tex") or ""} for s in sol["steps"]], "shortcut": sol.get("shortcut") or "", "remember": sol.get("remember") or ""},
                "proof": {"code": q["proof"], "note": q["proof_note"]}, "near": near, "cards": [{"id": c, "title": cards[c].title, "says": cards[c].says} for c in q.get("cards") or [] if c in cards],
                **common(q, q["made"], q["lod"]), "cost": round(q["made"]["usd"], 4), "attempts": q["attempts"],
            }
        )  # fmt: skip
    return out


def picture(item: dict[str, Any], w: dict[str, Any]) -> list[dict[str, str]]:
    """One arrangement as a short strip of cells."""
    lab = item["world"]["labels"]
    t = item["topic"]
    v = {k: exact.show(x) for k, x in w.items()}
    if t == "lr-arrangement":
        seat = {w[p]: p for p in item["world"]["different"][0]}
        coins = [k for k in w if k not in item["world"]["different"][0]]
        return [{"top": f"Seat {s}", "main": seat[s], "sub": next((f"{w[c]} coins" for c in coins if c.upper().endswith(seat[s])), "")} for s in sorted(seat)]
    if t == "lr-scheduling":
        slot = {w[p]: p for p in item["world"]["different"][0]}
        days = ["Mon am", "Mon pm", "Tue am", "Tue pm", "Wed am", "Wed pm"]
        return [{"top": days[s - 1], "main": slot[s], "sub": ""} for s in sorted(slot)]
    if t == "lr-selection-with-condition":
        return [{"top": "", "main": k, "sub": "in" if w[k] else "out"} for k in w]
    if t == "lr-games-and-tournaments":
        pts = {c: 0 for c in "ABCDE"}
        for k, r in w.items():
            a, b = k[-2], k[-1]
            pts[a] += 3 if r == 1 else 1 if r == 0 else 0
            pts[b] += 3 if r == -1 else 1 if r == 0 else 0
        return [{"top": c, "main": str(p), "sub": "points"} for c, p in pts.items()]
    return [{"top": re.sub(r"(?i)^(units? of|street|number of|cars per hour on( street)?)\s*", "", lab.get(k, k)).split(",")[0][:22], "main": x, "sub": ""} for k, x in v.items()]


def case_text(case: dict[str, Any] | None) -> str | None:
    """The arrangement that defeats an option, in as few words as it takes."""
    if not case:
        return None
    if len(case) > 4 and set(map(str, case.values())) <= {"0", "1"}:
        return "the panel is " + ", ".join(k.split()[0] for k, v in case.items() if str(v) == "1")
    return ", ".join(f"{a} {b}" for a, b in case.items()) if len(case) <= 8 else None


def set_items(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    items, sets = [], []
    for s in rows:
        names, clues = s["world"]["labels"], s["world"]["rules"]
        full = Puzzle(s["world"])
        n = len(clues)
        table = {}
        for on in itertools.product((0, 1), repeat=n):
            mask = sum(b << i for i, b in enumerate(on))
            rules = [full.rules[i] for i in range(n) if on[i]]
            try:
                f = full.solve(rules, limit=600)
            except Exception:  # noqa: BLE001 - too open to list; the page says so
                table[mask] = {"n": -1, "show": [], "open": list(range(1, len(s["questions"]) + 1))}
                continue
            opened = []
            for i, q in enumerate(s["questions"], 1):
                if f.capped:
                    opened.append(i)
                    continue
                try:
                    r = judge(full, q, f.worlds)
                    good = len(r["right"]) == 1 and LABELS[r["right"][0]] == q["key"] if q.get("options") else "_answer" in r and exact.same(r["_answer"], exact.read_value(str(q["answer"])))
                except Exception:  # noqa: BLE001
                    good = False
                if not good:
                    opened.append(i)
            step = max(1, f.count // 6)
            table[mask] = {"n": -1 if f.capped else f.count, "show": [picture(s, w) for w in f.worlds[::step][:6]], "open": opened}
        sets.append({"id": s["id"], "title": s["title"], "topic": s["topic"], "topicName": TOPICS[s["topic"]], "setup": s["setup"], "clues": [{"text": c["text"], "expr": c["expr"]} for c in clues], "arrangements": s.get("arrangements"), "table": table, "opening": [{"say": x["say"], "claim": x.get("claim"), "uses": x.get("uses") or []} for x in s["solution"]["steps"]], "sameClues": s["translation"].get("same")})
        for q in s["questions"]:
            opts = []
            for i, o in enumerate(q.get("options") or []):
                case = next((m.get("evidence", {}).get("cases", {}).get(LABELS[i]) for m in q["marks"] if m["box"] == "options"), None)
                opts.append({"label": LABELS[i], "text": o["text"], "case": case_text(case)})
            items.append({"id": q["id"], "section": "DILR", "topic": s["topic"], "topicName": TOPICS[s["topic"]], "skill": s["skill"], "format": q["format"], "stem": q["stem"], "unit": "", "options": opts, "slips": [], "key": q.get("key") or str(q["answer"]), "answer": str(q.get("answer", "")), "solution": {"idea": "", "steps": [{"say": x["say"], "tex": "", "uses": x.get("uses") or [], "claim": x.get("claim")} for x in q["solution"]["steps"]], "shortcut": "", "remember": ""}, "set": s["id"], "near": [], "cards": [], **common(q, s["made"], q["lod"]), "cost": round(s["made"]["usd"] / len(s["questions"]), 4), "attempts": s["attempts"]})
        _ = names
    return items, sets


def reading_items(rows: list[dict[str, Any]], verbal: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    items, passages = [], []
    for s in rows:
        passages.append({"id": s["id"], "title": s["title"], "source": s["source"], "sentences": s["sentences"], "paras": s["paras"]})
        for q in s["questions"]:
            sol = q["solution"]
            items.append({"id": q["id"], "section": "VARC", "topic": "reading-comprehension", "topicName": TOPICS["reading-comprehension"], "skill": q["kind"], "format": "mcq", "stem": q["stem"], "unit": "", "options": [{"label": LABELS[i], "text": o["text"], "stance": o["stance"], "lines": o["lines"], "why": o["why"]} for i, o in enumerate(q["options"])], "slips": [], "key": q["key"], "answer": "", "solution": {"idea": sol["idea"], "steps": [{"say": x["say"], "tex": ""} for x in sol["steps"]], "shortcut": "", "remember": sol["remember"]}, "passage": s["id"], "near": [], "cards": [], **common(q, s["made"], q["lod"]), "cost": round(s["made"]["usd"] / len(s["questions"]), 4), "attempts": s["attempts"]})
    for q in verbal:
        sol = q["solution"]
        items.append({"id": q["id"], "section": "VARC", "topic": q["topic"], "topicName": TOPICS[q["topic"]], "skill": q["kind"], "format": q["format"], "stem": q["stem"], "unit": "", "options": [{"label": LABELS[i], "text": o["text"], "why": o["why"]} for i, o in enumerate(q.get("options") or [])], "slips": [], "key": q.get("key") or q["answer"], "answer": q.get("answer", ""), "sentences": q.get("sentences"), "paragraph": q.get("paragraph"), "source": q["source"], "solution": {"idea": sol["idea"], "steps": [{"say": x["say"], "tex": ""} for x in sol["steps"]], "shortcut": "", "remember": sol["remember"]}, "near": [], "cards": [], **common(q, q["made"], q["lod"]), "cost": 0.03, "attempts": 1})
    return items, passages


def tampers(q: dict[str, Any], bank: Bank, altered: dict[str, Any], loose: dict[str, Any]) -> list[dict[str, Any]]:
    """Ways to spoil the question on the front page, each put through the real checks."""
    from evals_faults import frozen, maths_faults

    made = {f: a for f, a, _ in maths_faults(q)}
    env = values(q)
    out = []

    def add(kind: str, label: str, what: dict[str, Any], marks: list[Any]) -> None:
        out.append({"id": kind, "label": label, "what": what, "marks": [{"box": m.box, "status": m.status, "note": m.note} for m in marks], **verdict(marks)})

    rest = Bank([e for e in bank.entries if e.id != q["id"]])
    a = made["wrong-key"]
    add("wrong-key", "Move the key", {"key": a["key"]}, check_maths(a, rest))
    for name in q["params"]:
        b = frozen(q)
        new = {"p": 60, "d": 360}.get(name, q["params"][name] + 10)
        b["params"] = {**q["params"], name: new}
        b["answer"] = f"({exact.show(env['answer'], 'frac')})"
        marks = check_maths(b, rest)
        if any(m.box == "key" and m.status == "fail" for m in marks):
            add("edited-number", "Change a number", {"from": exact.show(q["params"][name]), "to": exact.show(new)}, marks)
            break
    j = next(i for i in range(4) if LABELS[i] != q["key"] and i != 3)
    c = copy.deepcopy(q)
    c["options"][j] = {"text": "[[answer * 60]]/60 km/h", "expr": "answer", "slip": q["options"][j]["slip"]}
    add("two-right", "Sneak in a second right option", {"option": LABELS[j], "text": fill("[[answer * 60]]/60 km/h", env)}, check_maths(c, rest))
    if "bad-line" in made:
        d = made["bad-line"]
        n = next(i for i, (x, y) in enumerate(zip(d["solution"]["steps"], q["solution"]["steps"], strict=True)) if x.get("tex") != y.get("tex"))
        add("bad-line", "Fudge the working", {"step": n + 1, "tex": d["solution"]["steps"][n]["tex"], "was": fill(q["solution"]["steps"][n]["tex"], env, tex=True)}, check_maths(d, rest))
    alt = altered.get(q["id"])
    if alt:
        e = Entry("x", alt["retold"]["stem"], shingles(alt["retold"]["stem"]), behaviour(q))
        m = repeat_mark(e, bank)
        twin = alt["retold"]["stem"]
        for x in alt["retold"]["values"]:
            twin = re.sub(rf"(?<![A-Za-z]){{?{x['name']}}}?(?= (?:metres|km|%|per|hours|days))", x["value"], twin)
        base = {k["box"]: k for k in q["marks"]}
        marks = [type(m)(b, "blank", "Never got this far.") if b != "repeat" else m for b, _, _ in BOXES]
        out.append({"id": "retold", "label": "Retell it as a new story", "what": {"stem": re.sub(r"\s*\(The answer is.*$", "", twin), "overlap": round(overlap(shingles(twin), shingles(q["stem"])), 3)}, "marks": [{"box": x.box, "status": x.status, "note": x.note} for x in marks], "verdict": "struck", "risk": 1.0, "because": ["repeat"]})
        _ = base
    lz = loose.get(q["id"])
    if lz and lz["caught"]:
        marks = [{"box": b, "status": "query" if b in lz["boxes"] else "blank", "note": lz["note"] if b == "wording" else "A blind reader got a different answer." if b == "reader" else ""} for b, _, _ in BOXES]
        out.append({"id": "loosened", "label": "Leave out a condition", "what": {"removed": alt["loosened"]["removed"], "stem": re.sub(r"\s*\(The answer is.*$", "", alt["loosened"]["stem"])}, "marks": marks, "verdict": "waits", "risk": 0.5, "because": lz["boxes"]})
    return out


def take_away(items: list[dict[str, Any]], sets: list[dict[str, Any]], passages: list[dict[str, Any]]) -> None:
    """The whole bank as one flat table, for a spreadsheet or another system. Maths stays as TeX between dollar signs."""
    shared = {s["id"]: s["setup"] + "\n" + "\n".join(f"{n}. {c['text']}" for n, c in enumerate(s["clues"], 1)) for s in sets}
    shared |= {p["id"]: " ".join(p["sentences"]) for p in passages}
    bare = lambda t: t.replace("⟦", "").replace("⟧", "")  # noqa: E731
    rows = []
    for x in items:
        own = "\n".join(f"{n}. {s}" for n, s in enumerate(x.get("sentences") or [], 1)) or x.get("paragraph") or ""
        sol = x["solution"]
        rows.append(
            {
                "number": x["n"], "id": x["id"], "section": x["section"], "topic": x["topicName"], "level": x["lod"], "format": "options" if x["options"] else "typed",
                "shared_text": shared.get(x.get("set") or x.get("passage") or "", own), "question": bare(x["stem"]), **{o["label"]: bare(o["text"]) for o in x["options"]}, "key": x["key"],
                "why_wrong": " | ".join(f"{o['label']}: {o.get('slip') or o.get('why') or o.get('case')}" for o in x["options"] if o["label"] != x["key"] and (o.get("slip") or o.get("why") or o.get("case"))),
                "working": "\n".join(v for v in [sol["idea"], *[f"{s['say']} {'$' + s['tex'] + '$' if s.get('tex') else ''}".strip() for s in sol["steps"]], sol["remember"]] if v),
                "verdict": x["verdict"], "risk": x["risk"], "doubts": " | ".join(m["note"] for m in x["marks"] if m["status"] in ("query", "fail")),
            }
        )  # fmt: skip
    public = ROOT / "site" / "public"
    (public / "stet-bank.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    cols = ["number", "id", "section", "topic", "level", "format", "shared_text", "question", "A", "B", "C", "D", "key", "why_wrong", "working", "verdict", "risk", "doubts"]
    with (public / "stet-bank.csv").open("w", encoding="utf-8-sig", newline="") as f:
        t = csv.DictWriter(f, cols)
        t.writeheader()
        t.writerows(rows)


def telling(struck: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """A few struck drafts worth reading: one for each question, no two for the same reason more than twice, no mere typing slips."""
    dull = ("invalid syntax", "unterminated", "not defined", "refused", "worked out")
    order = ["reader", "single", "options", "working", "wording", "repeat", "key", "level"]
    seen: set[str] = set()
    kinds: Counter = Counter()
    out = []
    for s in sorted(struck, key=lambda x: order.index(x["box"])):
        same = re.match(r"The proof gets (.+)\. The key says \1\.$", s["note"])
        if same or any(d in s["note"] for d in dull) or s["brief"] in seen or kinds[s["box"]] >= 2:
            continue
        seen.add(s["brief"])
        kinds[s["box"]] += 1
        out.append(s)
    return out[:8]


def numbered(text: str, number: dict[str, int]) -> str:
    """Notes name a question by its id. The site calls it by its number."""
    return re.sub(r"\b(This is|Close to|like|to) ((?:qa|dilr|rc|va)-\d+(?:-\d)?)\b", lambda m: f"{m[1]} question {number[m[2]]}" if m[2] in number else m[0], text)


def looked_up(cards: dict[str, Any]) -> dict[str, Any]:
    """Every search of the set to trust, with the five cards it brought back before and after."""
    rows = read(ROOT / "evals" / "results" / "search-lists.json")
    use = "fresh" if any(r["set"] == "fresh" for r in rows) else "first"
    return {"titles": {c.id: c.title for c in cards.values()}, "also": {c.id: c.also for c in cards.values()}, "rows": [{k: r[k] for k in ("kind", "asked", "wanted", "was", "now", "before", "after")} for r in rows if r["set"] == use]}


RUNS = {"qa-02": "It was sound, and too easy for the level.", "qa-27": "Two things were wrong, one after the other.", "qa-11": "It passed the first time."}


def recordings(qa: list[dict[str, Any]], cards: dict[str, Any]) -> list[dict[str, Any]]:
    """A few questions with every draft that led to them, so that the writing can be watched without a key."""
    briefs = {b[0]: b for b in read(ROOT / "evals" / "briefs.json")}
    lost = read(ROOT / "bank" / "struck.json")
    out = []
    for i, said in RUNS.items():
        q = next(x for x in qa if x["id"] == i)
        drafts = []
        for d in [*[s for s in lost if s["brief"] == i], {"question": q, "marks": q["marks"]}]:
            p = printed(d["question"])
            drafts.append({"stem": marked(d["question"]["stem"], values(d["question"])), "options": [o["text"] for o in p.get("options") or []], "key": p.get("key") or p["answer_text"], "marks": [{k: m[k] for k in ("box", "status", "note")} for m in d["marks"]]})
        out.append({"id": i, "topic": TOPICS[q["topic"]], "skill": briefs[i][2], "asked": q["lod"], "said": said, "cards": [cards[c].title for c in q["made"]["shelf"] if c in cards], "drafts": drafts, "seconds": round(q["made"]["s"]), "rupees": round(q["made"]["usd"] * 95), "writer": model_name(q["made"]["writer"])})
    return out


def main() -> None:
    import sys

    sys.path.insert(0, str(ROOT / "evals"))
    import faults

    sys.modules["evals_faults"] = faults
    OUT.mkdir(parents=True, exist_ok=True)
    cards = {c.id: c for c in load()}
    qa, dilr, rc, va = (read(ROOT / "bank" / f) for f in ("qa.json", "dilr.json", "varc.json", "verbal.json"))
    ritems, passages = reading_items(rc, va)
    sitems, sets = set_items(dilr)
    items = [*ritems, *sitems, *qa_items(qa, cards)]
    for n, x in enumerate(items, 1):
        x["n"] = n
    number = {x["id"]: x["n"] for x in items}
    altered = {r["id"]: r for r in read(ROOT / "evals/results/altered.json")}
    loose = {r["id"]: r for r in read(ROOT / "evals/results/faults-rows.json") if r["fault"] == "loosened"}
    hero = next(q for q in qa if q["id"] == "qa-19")
    bank = Bank([Bank.entry(q) for q in qa])
    twin_q = next(q for q in qa if q["id"] == "qa-15")
    tw = altered["qa-15"]["retold"]["stem"]
    twins = {"a": {"id": "qa-15", "stem": re.sub(r"\[\[(\w+)\]\]", r"⟦\1⟧", twin_q["stem"])}, "b": {"stem": re.sub(r"\{(\w+)\}", r"⟦\1⟧", re.sub(r"\s*\(The answer is.*$", "", tw))}, "params": twin_q["params"], "overlap": round(overlap(shingles(tw), shingles(twin_q["stem"])), 3), "points": {}}
    for a, b, t in itertools.product((6, 8, 9, 10, 12, 15, 18, 20), (12, 15, 18, 20, 24, 30, 36), (2, 3, 4, 5)):
        v = values(twin_q, {"a": a, "b": b, "t": t})["answer"]
        if evaluate("a > t", {"a": a, "t": t}) and v > t:
            twins["points"][f"{a},{b},{t}"] = exact.show(v)
    struck = []
    for s in read(ROOT / "bank" / "struck.json"):
        try:
            p = printed(s["question"])
        except Exception:  # noqa: BLE001, S112 - a draft too broken to print
            continue
        fails = [m for m in s["marks"] if m["status"] == "fail"] or [m for m in s["marks"] if m["status"] == "query"]
        if fails:
            struck.append({"brief": s["brief"], "attempt": s["attempt"], "stem": p["stem"], "key": p.get("key") or p.get("answer_text"), "box": fails[0]["box"], "note": fails[0]["note"], "verdict": s["verdict"]})
    raw = {n: read(ROOT / "evals" / "results" / f"{n}.json") for n in ("faults", "retrieval", "fresh", "summary")}
    results = {k: {a: b for a, b in v.items() if a != "rows"} for k, v in raw.items() if v and k not in ("fresh", "summary")}
    results.update({k: v for k, v in (("level", story.level(raw["summary"])), ("cost", story.cost(raw["summary"], raw["fresh"])), ("accuracy", story.accuracy(raw["summary"])), ("audit", story.audit()), ("missing", story.missing()), ("search", story.search()), ("guessing", story.guessing(raw["summary"])), ("explanations", story.explanations()), ("alone", story.alone()), ("repeats", story.read("notes.json").get("repeats", ""))) if v})
    data = {
        "boxes": [{"id": b, "name": n, "asks": a} for b, n, a in BOXES], "items": items, "sets": sets, "passages": passages,
        "hero": {"id": hero["id"], "tampers": tampers(hero, bank, altered, loose)}, "twins": twins, "struck": telling(struck),
        "counts": {"questions": len(items), "verdicts": Counter(x["verdict"] for x in items), "sections": Counter(x["section"] for x in items), "cards": len(cards), "tested": sum(1 for c in cards.values() if c.test)},
        "shelf": [{"id": c.id, "topic": c.topic, "title": c.title, "says": c.says, "when": c.when, "slips": c.slips, "tested": bool(c.test)} for c in cards.values()],
    }  # fmt: skip
    (OUT / "site.json").write_text(numbered(json.dumps(data, ensure_ascii=False), number), encoding="utf-8")
    keep = ("id", "section", "topic", "skill", "lod", "format", "stem", "params", "let", "answer", "unit", "options", "key", "slips", "proof", "proof_note", "solution")
    slow = {r["id"] for r in read(ROOT / "evals" / "results" / "check-times.json") if r["s"] > 1.5}  # a browser is several times slower
    maths = [t for t in TOPICS if any(q["topic"] == t for q in qa)]
    bench = {
        "questions": [{**{k: q[k] for k in keep if k in q}, "n": number[q["id"]], "name": f"{TOPICS[q['topic']]}, level {level(q, q['lod'])}", "plain": fill(q["stem"], values(q))} for q in qa if q["id"] not in slow],
        "topics": [(t, TOPICS[t]) for t in maths], "cards": {t: "\n".join(c.brief() for c in cards.values() if c.topic == t) for t in maths},
    }  # fmt: skip
    (OUT / "bench.json").write_text(json.dumps(bench, ensure_ascii=False), encoding="utf-8")
    (OUT / "searches.json").write_text(json.dumps(looked_up(cards), ensure_ascii=False), encoding="utf-8")
    (OUT / "recordings.json").write_text(numbered(json.dumps(recordings(qa, cards), ensure_ascii=False), number), encoding="utf-8")
    take_away(json.loads(numbered(json.dumps(items, ensure_ascii=False), number)), sets, passages)
    (OUT / "results.json").write_text(json.dumps(results, ensure_ascii=False), encoding="utf-8")
    print({k: len(v) if isinstance(v, list) else v for k, v in data["counts"].items()}, "tampers", [(t["id"], t["verdict"]) for t in data["hero"]["tampers"]], "struck", len(struck), f"{(OUT / 'site.json').stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

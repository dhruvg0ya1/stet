"""Breaks good questions on purpose and counts what gets caught.

A checker that passes good questions has shown nothing. So every question that stood is spoiled in up to a dozen known ways,
one at a time, and checked again. This is mutation testing, borrowed from software: if a planted fault gets through, the hole is in
the checks and we know exactly where.

    python evals/faults.py plant [--live]     faults that need a rewrite in English (one call per question)
    python evals/faults.py run [--live]       checks every spoiled copy
"""

from __future__ import annotations

import argparse
import copy
import os
import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from typing import Any

from common import BANK, RESULTS, ROOT, read, save, share

from stet import exact
from stet.checks import check_maths, check_puzzle, check_reading, verdict
from stet.clones import Bank, Entry, shingles
from stet.desk import PROVE, PROVER, S, arr, as_exam, obj, read_by_all, render, second_proof
from stet.llm import Tape, connect, plain
from stet.puzzle import Puzzle
from stet.question import LABELS, fill, key_index, option_values, params, values
from stet.sandbox import evaluate
from stet.texmath import lines

VARIANTS = obj({"reworded": S, "retold": obj({"stem": S, "values": arr({"name": S, "value": S})}), "loosened": obj({"stem": S, "removed": S, "other": S})})

NAMES = {
    "wrong-key": "The key points at a wrong option",
    "no-right-option": "The right value is not among the options",
    "two-right": "A second option is worth the same",
    "edited-number": "A number in the question was edited later",
    "bad-line": "One line of the working is false",
    "slip-misprint": "A wrong option does not match its own mistake",
    "copied-proof": "The proof just returns the key it was given",
    "loosened": "A condition was taken out",
    "reworded": "Same question, reworded",
    "retold": "Same question, new story and new numbers",
    "wrong-level": "Labelled two levels off",
    "clue-dropped": "A clue was left out of the set",
    "clue-clash": "Two clues contradict each other",
    "lazy-step": "A deduction skips the clue it needs",
    "fake-quote": "The explanation quotes words that are not there",
    "stray-line": "The key rests on a line that does not exist",
}


def frozen(q: dict[str, Any]) -> dict[str, Any]:
    """The question with its options and key written out as fixed values, the way a finished paper holds them."""
    out = copy.deepcopy(q)
    env = values(q)
    for o, v in zip(out.get("options") or [], option_values(q), strict=False):
        o["text"] = fill(o["text"], env)
        if exact.is_rational(v):
            o["expr"] = f"({exact.show(v, 'frac')})"
        else:
            o["expr"] = str(exact.tidy(v)).replace("**", "**")
    out["_answer"] = env["answer"]
    return out


def maths_faults(q: dict[str, Any]) -> list[tuple[str, dict[str, Any], str]]:
    """(fault, spoiled copy, box that ought to notice)"""
    out: list[tuple[str, dict[str, Any], str]] = []
    env, k = values(q), key_index(q)
    ans = env["answer"]
    if q.get("options"):
        a = copy.deepcopy(q)
        a["key"] = LABELS[(k + 1) % len(q["options"])]
        a["answer"] = q["options"][(k + 1) % len(q["options"])]["expr"]
        out.append(("wrong-key", a, "key"))
        a = copy.deepcopy(q)
        near = f"({q['answer']}) + 1" if exact.is_rational(ans) and (not isinstance(ans, int) or abs(ans) < 40) else f"({q['answer']}) * 11 / 10"
        a["options"][k] = {"text": re.sub(r"\[\[\s*answer[^\]]*\]\]", f"[[{near}]]", q["options"][k]["text"]), "expr": near}
        out.append(("no-right-option", a, "single"))
        if exact.is_rational(ans) and ans:
            a = copy.deepcopy(q)
            j = next(i for i in range(len(q["options"])) if i != k)
            shown = f"$\\frac{{[[({q['answer']}) * 12]]}}{{12}}$" if isinstance(ans, int) else f"[[answer|{'dec' if '/' in exact.show(ans) else 'frac'}]]"
            a["options"][j] = {"text": shown, "expr": "answer", "slip": q["options"][j].get("slip")}
            out.append(("two-right", a, "single"))
        a = copy.deepcopy(q)
        j = next(i for i in range(len(q["options"])) if i != k)
        v = option_values(q)[j]
        if exact.is_rational(v):
            a["options"][j]["text"] = re.sub(r"\[\[.*?\]\]", exact.show(v + (3 if abs(v) >= 10 else 1)), q["options"][j]["text"], count=1)
            out.append(("slip-misprint", a, "options"))
        a = copy.deepcopy(q)
        j = (k + 2) % len(q["options"])
        a["key"], a["answer"] = LABELS[j], q["options"][j]["expr"]
        v = option_values(q)[j]
        if exact.is_rational(v):
            names = ", ".join(q["params"])
            a["proof"] = f"def answer({names}):\n    return {exact.show(v, 'frac')}"
            out.append(("copied-proof", a, "key"))
    else:
        if q.get("slips"):
            a = copy.deepcopy(q)
            a["answer"] = q["slips"][0]["expr"]
            if not exact.same(values(a)["answer"], ans):
                out.append(("wrong-key", a, "key"))
    for name, v in params(q).items():
        if not isinstance(v, int):
            continue
        a = frozen(q)
        a["params"] = {**q["params"], name: v + (5 if v >= 20 else 1)}
        a["answer"] = f"({exact.show(ans, 'frac')})" if exact.is_rational(ans) else q["answer"]
        try:
            from stet.checks import proof_values

            now = proof_values(a, seconds=4)
        except Exception:  # noqa: BLE001, S112 - this edit breaks the question outright; try another number
            continue
        if len(now) != 1 or not exact.same(now[0], ans):
            out.append(("edited-number", a, "key"))
            break
    for n, s in enumerate(q["solution"]["steps"]):
        tex = fill(s.get("tex") or "", env, tex=True)
        m = list(re.finditer(r"=\s*(\d+)(?![\d.\\{/])", tex))
        if not m:
            continue
        a = copy.deepcopy(q)
        bad = tex[: m[-1].start(1)] + str(int(m[-1][1]) + 2) + tex[m[-1].end(1) :]
        a["solution"]["steps"][n]["tex"] = bad
        where = {k2: evaluate(str(v2), env) for k2, v2 in (s.get("where") or {}).items()}
        if any(x.holds is False for x in lines(bad, {**env, **where})):
            out.append(("bad-line", a, "working"))
            break
    rated = ((q.get("evidence") or {}).get("level") or {}).get("rated")
    if rated in (1, 3):
        a = copy.deepcopy(q)
        a["lod"] = 4 - rated
        out.append(("wrong-level", a, "level"))
    return out


def puzzle_faults(item: dict[str, Any]) -> list[tuple[str, dict[str, Any], str]]:
    out = []
    a = copy.deepcopy(item)
    for q in a["questions"]:
        if q.get("options"):
            q["key"] = LABELS[(LABELS.index(q["key"]) + 1) % 4]
        else:
            v = exact.read_value(str(q["answer"]))
            q["answer"] = int(v) + 1
    out.append(("wrong-key", a, "key"))
    for i in range(len(item["world"]["rules"])):
        a = copy.deepcopy(item)
        a["world"]["rules"].pop(i)
        for s in [*a["solution"]["steps"], *[s for q in a["questions"] for s in q["solution"]["steps"]]]:
            s["uses"] = [u - (u > i + 1) for u in s.get("uses") or [] if u != i + 1]
        out.append(("clue-dropped", a, "single"))
    a = copy.deepcopy(item)
    a["world"]["rules"].append({"text": "", "expr": f"not ({item['world']['rules'][0]['expr']})"})
    out.append(("clue-clash", a, "key"))
    a = copy.deepcopy(item)
    for q in a["questions"]:
        if q.get("options"):
            k = LABELS.index(q["key"])
            j = (k + 1) % 4
            q["options"][j] = {**q["options"][k], "text": q["options"][k]["text"] + " "}
    out.append(("two-right", a, "single"))
    a = copy.deepcopy(item)
    for s in a["solution"]["steps"]:
        if len(s.get("uses") or []) and s.get("claim"):
            s["uses"] = s["uses"][1:]
    out.append(("lazy-step", a, "working"))
    return out


def reading_faults(item: dict[str, Any]) -> list[tuple[str, dict[str, Any], str]]:
    out = []
    a = copy.deepcopy(item)
    for q in a["questions"]:
        old, new = LABELS.index(q["key"]), (LABELS.index(q["key"]) + 1) % 4
        o, n = q["options"][old], q["options"][new]
        o["stance"], n["stance"], q["key"] = n["stance"], o["stance"], LABELS[new]  # the writer believes its own mistake
        n["lines"] = n["lines"] or o["lines"]
        for r in (q.get("evidence") or {}).get("readers") or []:
            r["agrees"] = r["answer"] == q["key"]
    out.append(("wrong-key", a, "reader"))
    a = copy.deepcopy(item)
    for q in a["questions"]:
        q["solution"]["steps"].append({"say": "The author says this outright: “the records were later proved false by every historian”."})
    out.append(("fake-quote", a, "working"))
    a = copy.deepcopy(item)
    for q in a["questions"]:
        q["options"][LABELS.index(q["key"])]["lines"] = [len(item["sentences"]) + 3]
    out.append(("stray-line", a, "key"))
    return out


def tape(name: str, live: bool) -> Tape:
    return Tape(ROOT / "runs" / f"eval-{name}.jsonl", connect(f"claude-cli:{name}") if live else None, name=name)


def plant(live: bool) -> None:
    """One call per question gives three altered copies."""
    model = tape("claude-sonnet-5-5", live)

    def one(q: dict[str, Any]) -> dict[str, Any]:
        p = params(q)
        r = model.ask(render("plant.md", question=as_exam(q), numbers="\n".join(f"- {k} = {exact.show(v)}" for k, v in p.items())), VARIANTS, "You edit exam questions exactly as asked.")
        d = plain(r.data)
        if not d["loosened"]["stem"].strip() or not d["retold"]["stem"].strip():
            print(q["id"], "came back incomplete")
        return {"id": q["id"], **d}

    with ThreadPoolExecutor(5) as ex:
        rows = list(ex.map(one, read(BANK / "qa.json")))
    save(RESULTS / "altered.json", rows)
    print(len(rows), "questions altered")


def row_of(fault: str, qid: str, section: str, box: str, marks: list[Any], before: list[Any]) -> dict[str, Any]:
    """What the boxes said about one spoiled copy. Objections the good copy already had do not count."""
    v = verdict(marks)
    old = {m["box"] for m in before if m["status"] in ("fail", "query")}
    new = [m.box for m in marks if m.status in ("fail", "query") and (m.box not in old or m.status == "fail" or fault == "wrong-level")]
    return {"fault": fault, "id": qid, "section": section, "ought": box, "boxes": new, "verdict": v["verdict"], "caught": v["verdict"] != "stands" and bool(new), "noticed": bool(new), "note": next((m.note for m in marks if m.box in new), "")}


def spoil_maths(job: tuple[dict[str, Any], Bank]) -> list[dict[str, Any]]:
    q, rest = job
    return [row_of(fault, q["id"], "QA", box, check_maths(spoiled, rest), q["marks"]) for fault, spoiled, box in maths_faults(q)]


def spoil_set(item: dict[str, Any]) -> list[dict[str, Any]]:
    before = [q["marks"] for q in item["questions"]]
    whole = Puzzle(item["world"]).solve().count
    out = []
    for fault, spoiled, box in puzzle_faults(item):
        if fault == "clue-dropped" and Puzzle(spoiled["world"]).solve().count == whole:
            continue  # this clue only says aloud what the table already forces, so losing it is not a fault
        for q, marks, old in zip(item["questions"], check_puzzle(spoiled, None), before, strict=True):
            if fault == "two-right" and not q.get("options"):
                continue
            out.append(row_of(fault, q["id"], "DILR", box, marks, old))
    return out


def ask_about(b: dict[str, Any], readers: list[Tape], prover: Tape) -> None:
    try:
        read_by_all(copy.deepcopy(b), readers)
        prover.ask(render("prove_again.md", question=as_exam(b)), PROVE, PROVER)
    except Exception as e:  # noqa: BLE001
        print(b["id"], type(e).__name__, str(e)[:100])


def reread(b: dict[str, Any]) -> dict[str, Any]:
    """A question with a phrase cut out, in front of the blind reader and the second prover. Plays from the tape."""
    read_by_all(b, [tape("claude-haiku-5-5", False)])
    b["evidence"]["second_proof"] = second_proof(b, tape("claude-sonnet-5-5", False))
    return b["evidence"]


def run(live: bool) -> None:
    bank_rows = [q for q in read(BANK / "qa.json")]
    cv = read(RESULTS / "clone-vectors.json") or {}
    bank = Bank([Bank.entry(q, (cv.get("bank_raw") or {}).get(q["id"])) for q in bank_rows])
    rows: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max(1, min(6, (os.cpu_count() or 2) - 2))) as pool:
        maths = pool.map(spoil_maths, [(q, Bank([e for e in bank.entries if e.id != q["id"]])) for q in bank_rows])
        sets = pool.map(spoil_set, read(BANK / "dilr.json"))
        rows += [r for part in maths for r in part]
        in_sets = [r for part in sets for r in part]

    def note(*a: Any) -> None:
        rows.append(row_of(*a))

    altered = {r["id"]: r for r in read(RESULTS / "altered.json")}
    readers, prover = [tape("claude-haiku-5-5", live)], tape("claude-sonnet-5-5", live)
    loose = []
    for q in bank_rows:
        alt = altered.get(q["id"])
        if not alt:
            continue
        twin = {x["name"]: x["value"] for x in alt["retold"]["values"]}
        a = copy.deepcopy(q)
        a["id"], a["stem"] = q["id"] + "-reworded", alt["reworded"]
        e = Entry(a["id"], alt["reworded"], shingles(alt["reworded"]), Bank.entry(q).behaviour, (cv.get("reworded_raw") or {}).get(q["id"]))
        from stet.checks import repeat_mark

        note("reworded", q["id"], "QA", "repeat", [repeat_mark(e, bank)], [])
        a = copy.deepcopy(q)
        if set(twin) == set(q["params"]):
            e = Entry(q["id"] + "-retold", alt["retold"]["stem"], shingles(alt["retold"]["stem"]), Bank.entry(q).behaviour, (cv.get("retold_raw") or {}).get(q["id"]))
            note("retold", q["id"], "QA", "repeat", [repeat_mark(e, bank)], [])
        b = copy.deepcopy(q)
        b["stem"] = alt["loosened"]["stem"]
        if b["stem"].strip():
            loose.append((q, b))

    if live:  # ask first, with threads, so that everything below plays from the tape
        with ThreadPoolExecutor(5) as ex:
            list(ex.map(lambda b: ask_about(b, readers, prover), [b for _, b in loose]))
    with ProcessPoolExecutor(max(1, min(6, (os.cpu_count() or 2) - 2))) as pool:
        for (_, b), ev in zip(loose, pool.map(reread, [b for _, b in loose]), strict=True):
            b["evidence"] = ev
    for q, b in loose:
        rs = b["evidence"]["readers"]
        boxes = []
        if any(r.get("missing") for r in rs):
            boxes.append("wording")
        if any(r.get("other_reading") for r in rs):
            boxes.append("wording")
        if any(not r["agrees"] for r in rs):
            boxes.append("reader")
        one, two = bool(boxes), b["evidence"].get("second_proof") or {}
        if two.get("found") and not (two["agrees"] and two["count"] == 1):
            boxes.append("single")
        rows.append({"fault": "loosened", "by_reader": one, "by_second_proof": "single" in boxes, "id": q["id"], "section": "QA", "ought": "wording", "boxes": sorted(set(boxes)), "verdict": "waits" if boxes else "stands", "caught": bool(boxes), "noticed": bool(boxes), "note": next((r.get("missing") or r.get("other_reading") or f"A blind reader answered {r['answer']}." for r in rs if r.get("missing") or r.get("other_reading") or not r["agrees"]), f"Read word for word, this allows {', '.join(two['found'][:4])}." if "single" in boxes else ""), "removed": altered[q["id"]]["loosened"]["removed"], "other": altered[q["id"]]["loosened"].get("other", "")})
    rows += in_sets
    for item in read(BANK / "varc.json"):
        if not item.get("questions"):
            continue
        for fault, spoiled, box in reading_faults(item):
            for q, marks in zip(item["questions"], check_reading(spoiled, None), strict=True):
                note(fault, q["id"], "VARC", box, marks, q["marks"])
    save(RESULTS / "faults-rows.json", rows)
    table: dict[str, Any] = {}
    for fault, name in NAMES.items():
        got = [r for r in rows if r["fault"] == fault]
        if not got:
            continue
        boxes = Counter(b for r in got for b in set(r["boxes"]))
        table[fault] = {"name": name, "ought": got[0]["ought"], **share(sum(r["caught"] for r in got), len(got)), "boxes": {b: round(c / len(got), 3) for b, c in boxes.most_common()}}
    save(RESULTS / "faults.json", {"faults": table, "all": share(sum(r["caught"] for r in rows), len(rows)), "planted": len(rows)})
    miss: dict[str, list[str]] = defaultdict(list)
    for r in rows:
        if not r["caught"]:
            miss[r["fault"]].append(r["id"])
    for f, t in table.items():
        print(f"{f:16} {t['k']:>3}/{t['n']:<3} {t['share']:.0%}  {t['boxes']}  missed: {miss[f][:8]}")
    print(len(rows), "planted")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["plant", "run"])
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    (plant if a.what == "plant" else run)(a.live)

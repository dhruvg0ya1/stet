"""The command line.

stet mark bank/qa.json --id qa-11
stet fresh bank/qa.json --id qa-11
stet write --topic percentages --level 2 --model anthropic:claude-sonnet-5-5
stet shelf "milk is drawn off and replaced with water"
stet export bank/qa.json --to csv
stet audit old-bank.csv --model anthropic:claude-sonnet-5-5 --model gemini:gemini-3.5-flash
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

from stet.checks import BOXES, Mark, check_maths, verdict
from stet.question import LABELS, printed

SIGN = {"pass": "✓", "query": "?", "fail": "✗", "blank": "-"}
WORD = {"stands": "stet (let it stand)", "waits": "waits for a person", "struck": "struck out"}


def show(q: dict[str, Any], marks: list[Mark]) -> str:
    p = printed(q)
    out = [p["stem"], ""]
    for i, o in enumerate(p.get("options") or []):
        out.append(f"  {LABELS[i]}  {o['text']:<16}" + ("<- key" if LABELS[i] == q["key"] else f"if you {o['slip']}" if o.get("slip") else ""))
    if not p.get("options"):
        out.append(f"  Answer: {p['answer_text']}")
    out.append("")
    names = {b[0]: b[1] for b in BOXES}
    out += [f"  {SIGN[m.status]} {names[m.box]:<14} {m.note}" for m in marks]
    v = verdict(marks)
    return "\n".join([*out, "", f"  {WORD[v['verdict']]}, risk {v['risk']}"])


def pick(path: str, qid: str | None) -> list[dict[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = data if isinstance(data, list) else [data]
    if qid:
        rows = [q for q in rows if q["id"] == qid]
        if not rows:
            sys.exit(f"There is no {qid} in {path}.")
    return [q for q in rows if q.get("params")] or sys.exit("Nothing in that file has numbers to work with. Logic sets are marked by scripts/remark.py.")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="stet", description="Writes CAT-style questions and refuses to pass the ones it cannot prove.")
    sub = ap.add_subparsers(dest="do", required=True)
    for name, text in (("mark", "mark questions again"), ("fresh", "reissue a question with new numbers")):
        s = sub.add_parser(name, help=text)
        s.add_argument("file")
        s.add_argument("--id")
        s.add_argument("--json", action="store_true")
        s.add_argument("--seed", type=int, default=1)
    w = sub.add_parser("write", help="write a new question")
    w.add_argument("--topic", required=True)
    w.add_argument("--skill", default="your choice, as long as it makes the student think")
    w.add_argument("--level", type=int, choices=(1, 2, 3), default=2)
    w.add_argument("--typed", action="store_true", help="a typed answer, no options")
    w.add_argument("--model", required=True, help="anthropic:..., openai:..., gemini:..., ollama:...")
    w.add_argument("--reader", action="append", default=[], help="a model that reads it blind; may be repeated")
    w.add_argument("--out", help="save the question here")
    f = sub.add_parser("shelf", help="search the reference cards")
    f.add_argument("query")
    u = sub.add_parser("audit", help="look for faulty questions in a bank somebody else wrote")
    u.add_argument("file", help="CSV with question, A, B, C, D and key, or JSON")
    u.add_argument("--model", action="append", required=True, help="give two, from different makers if you can")
    u.add_argument("--out", default="audit.csv")
    e = sub.add_parser("export", help="write the bank for another system")
    e.add_argument("file")
    e.add_argument("--to", choices=("csv", "jsonl"), default="csv")
    a = ap.parse_args(argv)

    if a.do == "mark":
        for q in pick(a.file, a.id):
            marks = check_maths(q)
            print(json.dumps({"id": q["id"], "marks": [m.dict() for m in marks], **verdict(marks)}, ensure_ascii=False) if a.json else show(q, marks) + "\n")
    elif a.do == "fresh":
        from stet.browser import sibling

        for q in pick(a.file, a.id):
            r = json.loads(sibling(json.dumps(q), a.seed))
            if r.get("problem"):
                print(q["id"], r["problem"])
            elif a.json:
                print(json.dumps(r["question"], ensure_ascii=False))
            else:
                print(show(r["question"], check_maths(r["question"])) + "\n")
    elif a.do == "write":
        from stet.desk import Brief, write_maths
        from stet.llm import connect
        from stet.shelf import ready

        b = Brief("new", a.topic, a.skill, a.level, "tita" if a.typed else "mcq")
        cards = ready().find(f"{a.topic.replace('-', ' ')} {a.skill}", k=4, topic=a.topic)
        o = write_maths(b, connect(a.model), [connect(r) for r in a.reader], None, "\n".join(c.brief() for c in cards))
        if not o.final:
            sys.exit(f"No usable draft. {o.problem}")
        for n, d in enumerate(o.attempts, 1):
            print(f"Draft {n}: {WORD[d.verdict['verdict']]}")
        print("\n" + show(o.final.question, o.final.marks))
        if a.out:
            Path(a.out).write_text(json.dumps({**o.final.question, "marks": [m.dict() for m in o.final.marks], **o.final.verdict}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    elif a.do == "audit":
        from concurrent.futures import ThreadPoolExecutor

        from stet.audit import load, mark
        from stet.llm import connect

        if len(a.model) != 2:
            sys.exit("An audit needs two models, so that neither is taken at its word.")
        items, models = load(a.file), [connect(m) for m in a.model]
        with ThreadPoolExecutor(4) as ex:
            found = list(ex.map(lambda x: mark(x, models), items))
        with Path(a.out).open("w", encoding="utf-8-sig", newline="") as f:
            t = csv.writer(f)
            t.writerow(["id", "verdict", "printed key", "first says", "second says", "why", "question"])
            for x, r in sorted(zip(items, found, strict=True), key=lambda p: ("faulty", "look", "sound").index(p[1]["verdict"])):
                says = [y.get("option", y.get("error", "")) for y in r["reads"]]
                t.writerow([x["id"], r["verdict"], x["key"], *says, next((y["why"] for y in r["reads"] if y.get("why")), ""), x["question"]])
        print({v: sum(r["verdict"] == v for r in found) for v in ("faulty", "look", "sound")}, "written to", a.out)
    elif a.do == "shelf":
        from stet.shelf import ready

        for c in ready().find(a.query):
            print(f"{c.id:22} {c.title}\n{'':22} {c.says}\n")
    else:
        rows = [{**printed(q), "verdict": q.get("verdict"), "risk": q.get("risk")} for q in pick(a.file, None)]
        if a.to == "jsonl":
            for r in rows:
                print(json.dumps({k: r.get(k) for k in ("id", "section", "topic", "lod", "format", "stem", "options", "key", "answer_text", "solution", "verdict", "risk")}, ensure_ascii=False))
        else:
            out = csv.writer(sys.stdout)
            out.writerow(["id", "topic", "level", "format", "question", "A", "B", "C", "D", "key", "answer", "verdict"])
            for r in rows:
                opts = [o["text"] for o in r.get("options") or []] + [""] * 4
                out.writerow([r["id"], r["topic"], r["lod"], r["format"], r["stem"], *opts[:4], r.get("key", ""), r["answer_text"], r["verdict"]])


if __name__ == "__main__":
    main()

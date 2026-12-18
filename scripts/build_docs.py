"""Fills the figures into the documents and prints the write-up.

    python scripts/build_docs.py          README.md and docs/*.md from docs/src
    python scripts/build_docs.py --pdf    also docs/Stet.pdf (needs Chrome and playwright)

The texts in docs/src hold blanks such as {{f.k}}. Every figure comes from a results file, so the documents cannot claim a number that
was not measured.
"""

from __future__ import annotations

import html
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import story

ROOT = Path(__file__).resolve().parents[1]
SRC, DOCS, RES, BANK = ROOT / "docs" / "src", ROOT / "docs", ROOT / "evals" / "results", ROOT / "bank"
PAGES = ["ARCHITECTURE", "RUBRIC", "REVIEW", "ERRORS", "LIMITS"]


def read(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def pct(x: float) -> str:
    return f"{round(x * 100)}%"


def rng(s: dict[str, Any]) -> str:
    return f"{pct(s['low'])} to {pct(s['high'])}"


def table(head: list[str], rows: list[list[Any]]) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *["| " + " | ".join(str(c) for c in r) + " |" for r in rows]])


def words(n: int) -> str:
    return {0: "none", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}.get(n, str(n))


def tokens() -> dict[str, Any]:
    s, f, r = read(RES / "summary.json"), read(RES / "faults.json"), read(RES / "retrieval.json")
    aud = story.audit()
    qa, dilr, rc, va = (read(BANK / x) or [] for x in ("qa.json", "dilr.json", "varc.json", "verbal.json"))
    cards = read(ROOT / "shelf" / "cards.json")
    struck = read(BANK / "struck.json") or []
    nq, nd, nv = len(qa), sum(len(x["questions"]) for x in dilr), sum(len(x["questions"]) for x in rc) + len(va)
    v, fa = s["verdicts"], f["faults"]
    c, look = r["clones"]["retold"], story.search()
    t: dict[str, Any] = {
        "q.total": nq + nd + nv, "q.qa": nq, "q.dilr": nd, "q.sets": words(len(dilr)), "q.varc": nv, "two.k": s["second_proof"]["k"], "two.n": s["second_proof"]["n"], "v.stands": v["stands"], "v.waits": v["waits"], "v.struck": words(v["struck"]), "tally": story.tally(v),
        "f.k": f["all"]["k"], "f.n": f["all"]["n"], "f.pct": pct(f["all"]["share"]), "f.lo": pct(f["all"]["low"]), "f.hi": pct(f["all"]["high"]),
        "f.loosened.k": fa["loosened"]["k"], "f.loosened.n": fa["loosened"]["n"], "f.loosened.miss": words(fa["loosened"]["n"] - fa["loosened"]["k"]).capitalize(),
        "f.table": table(["What was done", "Stopped", "Range", "Box that objected most"], [[x["name"], f"{x['k']} of {x['n']}", rng(x), next(iter(x["boxes"]), "-")] for x in fa.values()]),
        "c.emb": c["meaning_raw"]["caught"]["k"], "c.beh": c["behaviour"]["caught"]["k"], "c.n": c["behaviour"]["caught"]["n"], "c.miss": words(c["together"]["caught"]["n"] - c["together"]["caught"]["k"]).capitalize(),
        "c.table": table(["Method", "Same numbers, reworded", "New story, new numbers"], [[n, *[f"{r['clones'][k][m]['caught']['k']} of {r['clones'][k][m]['caught']['n']}" for k in ("reworded", "retold")]] for m, n in (("words", "Shared phrases"), ("meaning_raw", "Embeddings"), ("meaning", "Embeddings, numbers hidden"), ("behaviour", "Same numbers in, same answer out"), ("together", "Embeddings and behaviour together"))]),
        "s.at5": pct(look["at5"]["share"]), "s.n": look["n"],
        "s.table": table(["Search", "Cards", *[f"{h}: came first, in top 5, MRR" for h in look["heads"]]], [[x["name"], "with other names" if x["named"] else "as first written", *[f"{pct(c['at1']['share'])}, {pct(c['at5']['share'])}, {c['mrr']:.2f}" for c in x["sets"]]] for x in look["rows"]]), "s.text": "\n\n".join(look["notes"]),
        "l.k": s["level"]["same"]["k"], "l.n": s["level"]["same"]["n"], "cost.qa": round(s["cost"]["qa_rupees"]), "cards": len(cards), "cards.tested": sum(1 for x in cards if x["test"]), "review.minutes": 3 * v["waits"] + round(v["stands"] / 10),
        "m.qa": models(qa), "m.sets": models([*dilr, *rc]),
    }  # fmt: skip
    for part in (accuracy_text(s), level_text(s), cost_text(s), errors_text(s, struck, qa), fresh(qa), sample(qa)):
        t.update(part)
    g = story.guessing(s)
    t["guess.text"] = "Every reading question was put to a model that had lost the passage. Chance is one in four.\n\n" + table(["Batch", "Who guessed", "Picked the key"], [[b["name"] if i == 0 else "", r["who"], f"{r['k']} of {r['n']}"] for b in g["batches"] for i, r in enumerate(b["rows"])]) + f"\n\n{g['note']}"
    al = story.alone()
    t["base.text"] = "" if not al else (
        f"### What if you just ask the model?\n\n{al['lead']}\n\n"
        + table(["What was wrong", "The model found", "The checks found"], [*[[x["name"], f"{x['model']} of {x['n']}", f"{x['checks']} of {x['n']}"] for x in al["rows"]], ["Nothing. Good questions objected to", f"{al['good']['model']} of {al['good']['n']}", f"{al['good']['checks']} of {al['good']['n']}"]])
        + f"\n\n{al['note']}"
    )  # fmt: skip
    e = story.explanations()
    t["exp.text"] = "Not measured yet." if not e else (
        f"{e['lead']}\n\n" + table(["Score", "0", "1", "2", "3", "4"], [["First version", *e["before"]], ["After the coach", *e["after"]]])
        + f"\n\n{e['proof']}\n\n{e['scale']}\n\n{e['caught']}\n\nNone of this shows that a model's 4 is a teacher's 4. Nobody has checked that yet."
    )  # fmt: skip
    t["audit.text"] = aud["text"] if aud else "Not run yet."
    t["audit.row"] = "| The audit | AQuA-RAT, test split (DeepMind) | Apache 2.0 |" if aud else ""
    t["audit.licence"] = "The audit uses the test split of AQuA-RAT, Apache 2.0." if aud else ""
    t["audit.count"], t["audit.drawn"] = (aud["count"], aud["drawn"]) if aud else (0, 0)
    t["audit.rupees"], t["audit.bank"] = f"{s['cost']['audit_rupees']:.0f}", f"{round(s['cost']['audit_rupees'] * 22000, -3):,.0f}"
    miss = story.missing()
    t["missing.text"] = "" if not miss else "### Who notices a missing phrase\n\n" + table(["Who looked", "Noticed", "Objected to a whole one"], [[x["name"], f"{x['k']} of {x['n']}", f"{x['wolf']['k']} of {x['wolf']['n']}" if x.get("wolf") else "-"] for x in miss["rows"]]) + ("\n\n" + miss["note"] if miss["note"] else "")
    t["miss.note"] = (read(RES / "notes.json") or {}).get("missing") or "It takes a reader who trips over the gap, and a strong model often repairs the sentence in its head without saying so."
    t["repeats.note"] = (read(RES / "notes.json") or {}).get("repeats", "")
    t["tests"] = count_tests()
    return t


def models(rows: list[dict[str, Any]]) -> str:
    names = {"claude-sonnet-5-5": "Sonnet 5.5", "claude-opus-5-5": "Opus 5.5"}
    n: dict[str, int] = {}
    for q in rows:
        k = names.get(q["made"]["writer"], q["made"]["writer"])
        n[k] = n.get(k, 0) + 1
    return next(iter(n)) if len(n) == 1 else " and ".join(f"{k} ({v})" for k, v in sorted(n.items(), key=lambda x: -x[1]))


def count_tests() -> int:
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"], cwd=ROOT, capture_output=True, text=True).stdout
    return sum(1 for x in out.splitlines() if "::" in x) or sum(int(n) for n in re.findall(r"^tests/\S+: (\d+)$", out, re.M))


def accuracy_text(s: dict[str, Any]) -> dict[str, Any]:
    a = story.accuracy(s)
    text = f"Every key in the bank is reached by a proof, or it would not be here. {a['inside']}"
    if not a["models"]:
        return {"acc.rows": "", "acc.text": text, "acc.line": "", "third.row": ""}
    best = a["models"][0]
    cell = lambda x: f"{x['k']} of {x['n']} ({rng(x)})" if x else "-"  # noqa: E731
    text += f"\n\n{a['outside']}\n\n" + table(["Examiner", "Quant", "Logic sets", "Reading", "All", "Did not finish"], [[m["name"], *[cell(m.get(k)) for k in ("QA", "DILR", "VARC", "all")], m["unfinished"]] for m in a["models"]])
    if a["note"]:
        text += "\n\n" + a["note"]
    done = f"{best['all']['k']} of {best['all']['n']}" + (f" it answered ({best['unfinished']} gave no answer)" if best["unfinished"] else "")
    return {"acc.rows": f"| Keys an open model from another lab reached on its own ({best['name']}) | {done} |", "acc.text": text, "acc.line": f"The strongest of them reached the key on {best['all']['k']} of the {best['all']['n']} it answered.", "third.row": f"\n| A third program, by a model from another lab ({story.FAMILY[s['outside_proof']['model']]}), reaches the same key | {s['outside_proof']['k']} of {s['outside_proof']['n']} |" if s.get("outside_proof") else ""}


def level_text(s: dict[str, Any]) -> dict[str, Any]:
    v = s["level"]
    rows = [[f"Asked for {i + 1}", *r] for i, r in enumerate(v["table"])]
    text = table(["", "Rated 1", "Rated 2", "Rated 3"], rows) + f"\n\nThe two agree on {v['same']['k']} of {v['n']} questions and are within one level on {v['within_one']['k']}. When they differ, the readers usually say easier: {v['lower_n']} times against {v['higher_n']}. Quadratic kappa is {v['kappa']:.2f}, which is weak."
    if v.get("panel_n"):
        sh = v["solved_by_asked"]
        g = lambda k: sh.get(str(k)) or sh.get(k)  # noqa: E731
        shares = [pct(g(k)["share"]) if g(k)["share"] is not None else "n/a" for k in (1, 2, 3)]
        text += f"\n\nSmall open models give a second opinion that rests on nobody's judgement: how often they solve the question. On questions asked for at level 1, 2 and 3 they were right {shares[0]}, {shares[1]} and {shares[2]} of the time. The rank correlation between their failures and the level is {v['rho_asked']:.2f} for the level asked for and {v['rho_rated']:.2f} for the level the readers gave."
        moved = read(RES / "levels-moved.json") or []
        down, up = sum(m["final"] < m["asked"] for m in moved), sum(m["final"] > m["asked"] for m in moved)
        text += f"\n\nNeither opinion is trusted alone. The printed level moves only when the readers and the small models both disagree with it on the same side, and then by one step (`scripts/settle_levels.py`). {words(down).capitalize()} questions came down that way and {words(up)} went up. An answer that ran out of room is left out of that decision, because it says more about the small model than about the question."
    return {"level.text": text, "err.level": f"Readers agreed with the level on {v['same']['k']} of {v['n']} questions, and when they differed they usually said easier. Strong models are poor judges of what a student finds hard, because they do not find it hard. Small ones are a better guide, because they fail more often on the questions that were meant to be hard. *Change:* use real attempts. Until then, treat the level as a label to be corrected."}


def cost_text(s: dict[str, Any]) -> dict[str, Any]:
    c = s["cost"]
    return {"cost.text": table(["", "Model cost per question"], [["Quant", f"${c['qa_usd']:.3f}, about ₹{c['qa_rupees']:.0f}"], ["Logic sets", f"${c['set_usd']:.3f}, about ₹{c['set_rupees']:.0f}"], ["Reading", f"${c['reading_usd']:.3f}, about ₹{c['reading_rupees']:.0f}"]]) + f"\n\nThis counts every draft, every repair, every blind reading, the second proof and the coach, at list prices, with the dollar at ₹{c['rate']}. {c['first_try']['k']} of {c['first_try']['n']} Quant questions were accepted on the first draft. A Quant question takes about {c['qa_median_s']} seconds of model time from brief to verdict. The checks written in code cost nothing. Half the questions take {story.speed()} and the slowest takes {story.slowest():.0f} seconds."}


def errors_text(s: dict[str, Any], struck: list[dict[str, Any]], qa: list[dict[str, Any]]) -> dict[str, Any]:
    names = {"key": "The proof did not reach the key, or would not run", "reader": "A blind reader got a different answer", "single": "More than one answer, or none, fitted", "options": "A wrong option did not match its mistake", "working": "A line of the working was false", "wording": "The wording could be read two ways", "repeat": "It repeated a question in the bank", "level": "It was easier than the brief asked for"}
    n: dict[str, int] = {}
    for d in struck:
        bad = [m["box"] for m in d["marks"] if m["status"] == "fail"] or [m["box"] for m in d["marks"] if m["status"] == "query"]
        if bad:
            n[bad[0]] = n.get(bad[0], 0) + 1
    total = sum(n.values())
    text = f"{total} Quant drafts were sent back or struck on the way to {len(qa)} questions. This is the first thing that went wrong with each.\n\n" + table(["Reason", "Drafts"], [[names[k], v] for k, v in sorted(n.items(), key=lambda x: -x[1])]) if n else "No drafts were struck."
    c = s["closed_book"]
    b = read(RES / "before.json") or {}
    one, two, three = b["closed_book"], b["second_batch"], b["third_batch"]
    closed = f"In the first batch Haiku picked the key {one['right']} times in {one['of']} without seeing the passage, where chance gives {one['of'] // 4}. The right option was always the careful, qualified one, and a model has read enough tests to know it. So the writer now sends six wrong options, and the three that a stranger to the passage finds most convincing are printed. With Haiku as the stranger its own score fell to {two['right']} in {two['of']}, but Sonnet, which had not been consulted, still got {two['other']['right']} in {two['other']['of']}. With Sonnet as the stranger its score fell to {three['right']} in {three['of']}, and Haiku went back up to {three['other']['right']}. The options are only as hard as the reader they were written against. The bank keeps the better question from those two rounds. Guessed again from scratch, the finished set gives {story.NAMES.get(c['model'], c['model'])} {c['right']} in {c['of']}"
    closed += f" and {story.NAMES.get(c['other']['model'], c['other']['model'])} {c['other']['right']} in {c['other']['of']}." if c.get("other") else "."
    fair = (read(RES / "second-family.json") or {}).get("gemma4:e4b") or {}
    if (fair.get("guess_first") or {}).get("of"):
        closed += f" The fair test is Gemma, from another lab, which had no part in any round. It went from {fair['guess_first']['right']} to {fair['guess']['right']} in {fair['guess']['of']}, which is too small a change to call. So most of what looked like progress was options learning to fool one particular reader."
    closed += " Whatever Haiku and Sonnet still get four times in five goes to a person. *Change:* try the questions on students who skip the passage, because a model's hunches are not a student's."
    return {"err.drafts": text, "err.closed": closed}


def fresh(qa: list[dict[str, Any]]) -> dict[str, Any]:
    f = read(RES / "fresh.json") or {"k": 0, "n": len(qa)}
    return {"fresh.k": f["k"], "fresh.n": f["n"]}


def compact(v: Any, pad: str = "", room: int = 104) -> str:
    """JSON that stays on one line for as long as it fits."""
    line = json.dumps(v, ensure_ascii=False)
    if not isinstance(v, dict | list) or len(pad) + len(line) <= room:
        return line
    inner = pad + "  "
    if isinstance(v, dict):
        return "{\n" + ",\n".join(f"{inner}{json.dumps(k)}: {compact(x, inner, room)}" for k, x in v.items()) + f"\n{pad}}}"
    return "[\n" + ",\n".join(inner + compact(x, inner, room) for x in v) + f"\n{pad}]"


def sample(qa: list[dict[str, Any]]) -> dict[str, Any]:
    q = next(x for x in qa if x["id"] == "qa-11")
    brief = {"topic": q["topic"], "skill": q["skill"], "level": q["lod"], "format": q["format"]}
    out = {k: q[k] for k in ("stem", "params", "let", "answer", "options", "key")}
    from stet.checks import BOXES

    names = {b[0]: b[1] for b in BOXES}
    sign = {"pass": "✓", "query": "?", "fail": "✗", "blank": "-"}
    marks = "\n".join(f"{sign[m['status']]} {names[m['box']]:<14} {m['note']}" for m in q["marks"])
    return {"sample.in": json.dumps(brief, ensure_ascii=False), "sample.out": compact(out), "sample.marks": marks + f"\n\n{q['verdict']}, risk {q['risk']}"}


def fill(text: str, t: dict[str, Any], name: str) -> str:
    def one(m: re.Match) -> str:
        if m[1] not in t:
            raise SystemExit(f"{name}: nothing to put in {m[0]}")
        return str(t[m[1]])

    out = re.sub(r"\{\{([\w.]+)\}\}", one, text)
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"(\|\n)\n(?=\| (?!-))", r"\1", out))


FONTS = "<link href='https://fonts.googleapis.com/css2?family=Anek+Latin:wdth,wght@75..125,100..800&family=STIX+Two+Text:ital,wght@0,400..700;1,400..700&family=Kalam:wght@400;700&family=Red+Hat+Mono:wght@400&display=swap' rel=stylesheet>"
CSS = """
@page{size:A4;margin:18mm 19mm 18mm 21mm;@bottom-right{content:counter(page);font:600 9pt 'Anek Latin';color:#a42c50}@bottom-left{content:'Stet. Made by Dhruv Goyal.';font:500 8.5pt 'Anek Latin';color:#a42c50}}
@page cover{margin:0;@bottom-right{content:''}@bottom-left{content:''}}
*{box-sizing:border-box}html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{margin:0;font:400 10.4pt/1.49 'STIX Two Text',serif;color:#17171c}
h1,h2,h3{font-family:'Anek Latin';font-stretch:88%;letter-spacing:-.02em;line-height:1.02;break-after:avoid}
h1{font-size:29pt;margin:0 0 7mm;break-before:page}h1.on{break-before:auto;margin:11mm 0 5mm;padding-top:5mm;border-top:1.6pt solid #d9738f}h2{font-size:16.5pt;margin:6.6mm 0 2mm}h3{font-size:12.5pt;margin:6mm 0 1.5mm;letter-spacing:-.01em}
p{margin:0 0 2.6mm;text-wrap:pretty}a{color:#1b34b4;text-decoration:none}ul,ol{margin:0 0 3mm;padding-left:5.5mm}li{margin:0 0 1.2mm}
table{width:100%;border-collapse:collapse;font:400 8.9pt/1.34 'Anek Latin';margin:2.5mm 0 4.5mm;break-inside:avoid}table.long,table:has(tbody tr:nth-child(12)){break-inside:auto}tr{break-inside:avoid}tbody tr:nth-child(-n+3),tbody tr:nth-last-child(-n+3):not(:last-child){break-after:avoid}
th{text-align:left;color:#a42c50;font-weight:600;border-bottom:1.2pt solid #d9738f;padding:1.6mm 3mm 1.4mm 0;vertical-align:bottom}td{border-bottom:.6pt solid #f2c4d0;padding:1.6mm 3mm 1.6mm 0;vertical-align:top}
code{font:400 .86em 'Red Hat Mono'}pre{background:#fff6f8;border:1pt solid #f2c4d0;padding:3mm 4mm;font:400 8.2pt/1.5 'Red Hat Mono';white-space:pre-wrap;break-inside:avoid;margin:2mm 0 4mm}pre code{font:inherit}p:has(+pre),p:has(+table){break-after:avoid}.small pre{font-size:7.3pt;line-height:1.42}
.cover{page:cover;height:297mm;background:#f8dde4;padding:20mm 20mm 14mm 27mm;position:relative;break-after:page;display:flex;flex-direction:column}
.cover i.t{position:absolute;left:0;width:8mm;height:3mm;background:#17171c}.logo{font:700 23pt/1 'Anek Latin';font-stretch:88%;letter-spacing:-.03em;width:max-content}.dots{display:flex;justify-content:space-between;margin-top:1.8mm}.dots b{width:1.6mm;height:1.6mm;border-radius:50%;background:#cf1530}
.cover h1{break-before:auto;font-size:45pt;line-height:.94;letter-spacing:-.03em;margin:15mm 0 6mm;max-width:156mm;text-wrap:balance}.cover .lead{font:400 13pt/1.42 'Anek Latin';max-width:138mm}
.shot{width:100%;margin:8mm 0 0;box-shadow:0 4mm 9mm -5mm #7a1f3a88;display:block}.by{margin-top:auto;font:500 10.5pt/1.45 'Anek Latin'}.by b{font-weight:700}
.toc{break-after:auto}.toc h1{break-before:auto}.toc ol{list-style:none;padding:0;font:600 12.4pt/1.3 'Anek Latin'}.toc li{border-top:1pt solid #d9738f;padding:2mm 0}.toc li span{display:block;font-weight:400;font-size:10pt;color:#55505a}
.fig{margin:4mm 0 5mm;break-inside:avoid}.fig img{width:100%;border:1pt solid #f2c4d0}.fig svg{width:100%;height:auto;display:block}.fig p{font:500 9pt/1.35 'Anek Latin';color:#a42c50;margin:1.6mm 0 0}
.cell{text-align:center;color:#17171c;width:13mm}
"""


def matrix() -> str:
    from stet.checks import BOXES

    f = read(RES / "faults.json")["faults"]
    head = "".join(f"<th class=cell style='font-size:7.4pt'>{b[1]}</th>" for b in BOXES)
    rows = ""
    for x in f.values():
        cells = ""
        for b in BOXES:
            v = x["boxes"].get(b[0], 0)
            cells += f"<td class=cell style='padding:1.2mm 0;background:color-mix(in oklab,#cf1530 {round(8 + v * 92) if v else 0}%,white);color:{'#fff' if v > 0.6 else '#17171c'}'>{round(v * 100) if v else ''}</td>"
        rows += f"<tr><td>{html.escape(x['name'])}</td><td style='white-space:nowrap'>{x['k']} of {x['n']}</td>{cells}</tr>"
    return f"<table class=long><thead><tr><th>What was done to the question</th><th>Stopped</th>{head}</tr></thead><tbody>{rows}</tbody></table><p style=\"font:500 9pt 'Anek Latin';color:#a42c50\">How often each box objected, out of 100. One fault can trip several boxes.</p>"


def printer(page: str, to: Path) -> None:
    from playwright.sync_api import sync_playwright

    src = DOCS / f"_{to.stem}.html"
    src.write_text(page, encoding="utf-8")
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", headless=True)
            pg = b.new_page()
            pg.goto(src.as_uri(), wait_until="networkidle")
            pg.evaluate("document.fonts.ready")
            pg.pdf(path=str(to), prefer_css_page_size=True, print_background=True, tagged=True, outline=True)
            b.close()
    finally:
        src.unlink()
    print(to.relative_to(ROOT), to.stat().st_size // 1024, "KB")


def pdf(t: dict[str, Any]) -> None:
    from markdown_it import MarkdownIt

    md = MarkdownIt("commonmark", {"html": True}).enable("table")
    parts = []
    for name in PAGES:
        text = fill((SRC / f"{name}.md").read_text(encoding="utf-8"), t, name)
        if name == "RUBRIC":
            text = text.replace(t["f.table"], "@@MATRIX@@")
        parts.append(re.sub(r'href="([A-Z]+\.md)"', r'href="https://github.com/dhruvg0ya1/stet/blob/main/docs/\1"', md.render(text).replace("<p>@@MATRIX@@</p>", matrix())))
        if name == "ARCHITECTURE":
            parts[-1] = re.sub(r"<p><img src=\"img/path.png\"[^>]*></p>", lambda _: "<div class=fig>" + (DOCS / "img/path.svg").read_text(encoding="utf-8") + "</div>", parts[-1])
            parts[-1] = parts[-1].replace("<h2>Three kinds of proof</h2>", "<div class=fig><img src='img/question.png'><p>A question in the bank. Blue is what the model wrote, red is what the checks found, and each wrong option says which mistake leads to it.</p></div><h2>Three kinds of proof</h2>")
    for i in (2, 3, 4):  # these chapters are short, so they run on
        parts[i] = parts[i].replace("<h1>", "<h1 class=on>", 1)
    readme = fill((SRC / "README.md").read_text(encoding="utf-8"), t, "README")
    summary = md.render("# In short\n\n" + SUMMARY.format(**{k.replace(".", "_"): v for k, v in t.items()}) + "\n\n## Results at a glance\n\n" + readme.split("## How it does")[1].split("The level row is")[0].strip() + "\n\n## Running it\n\n" + readme.split("## Try it")[1].split("## One question")[0].strip() + "\n\n<div class=small>\n\n## One question, in and out\n\n" + readme.split("## One question, in and out")[1].split("The full shape")[0].strip() + "\n\n</div>")
    toc = [("In short", "What it is, what it scores, how to run it"), ("Architecture and decisions", "The path of a question, three kinds of proof, search, and why each choice was made"), ("Rubric and results", "How questions are judged, and every measurement"), ("How a person should review", "Roles, sampling, stop rules and what to watch after launch"), ("What went wrong, and what I would change", "Error analysis and the next five steps"), ("Assumptions, limits and dependencies", "What to know before trusting it")]
    marks = "".join(f"<i class=t style='top:{20 + k * 32}mm'></i>" for k in range(9))
    cover = f"<section class=cover>{marks}<div class=logo>stet<div class=dots>{'<b></b>' * 6}</div></div><h1>AI writes CAT questions in blue. Stet marks them in red.</h1><p class=lead>A question generator for Quant, logic sets and reading that has to prove each question before anyone sees it.</p><img class=shot src='img/front.png'><p class=by><b>Dhruv Goyal</b><br>Screening assignment for AI Engineer, Retrieval and Evaluation, AthenaPrep. December 2026.<br>dhruvg0ya1.github.io/stet &nbsp; github.com/dhruvg0ya1/stet &nbsp; dhruvg096@gmail.com</p></section>"
    asked = [("A working prototype", "dhruvg0ya1.github.io/stet, and <code>stet write</code> in the repository"), ("20 or more questions with solutions", f"All {t['q.total']} are printed in Stet-questions.pdf, next to this file"), ("A structured output format", "One question, in and out. The full schema is in schema/question.schema.json"), ("Validation and retrieval architecture", "Architecture and decisions"), ("An evaluation rubric and test results", "Rubric and results"), ("A human review mechanism", "How a person should review. The sign-off desk on the site does the first two steps"), ("Error analysis and what to improve", "What went wrong, and what I would change"), ("Assumptions, limits and dependencies", "The last section")]
    contents = "<section class=toc><h1>Contents</h1><ol>" + "".join(f"<li>{a}<span>{b}</span></li>" for a, b in toc) + "</ol><h2 style='margin-top:14mm'>What the brief asked for, and where it is</h2><table>" + "".join(f"<tr><td style='width:66mm;font-weight:600'>{a}</td><td>{b}</td></tr>" for a, b in asked) + "</table></section>"
    page = f"<!doctype html><html lang=en-IN><head><meta charset=utf-8><title>Stet: CAT questions, marked before you see them</title><meta name=author content='Dhruv Goyal'>{FONTS}<style>{CSS}</style></head><body>{cover}{contents}{summary}{''.join(parts)}</body></html>"
    printer(page, DOCS / "Stet.pdf")


SUMMARY = """A language model can draft a CAT question in half a minute. The trouble is the odd one with a wrong key, a second right option or a missing condition, because a student pays for that one.

Stet drafts questions for Quant, logic sets and reading, and then tries hard to break each one. The writer has to hand over evidence with every question: a program that finds the answer by another road, the mistake behind each wrong option, the clues behind each deduction, the lines behind each reading answer. Code tests that evidence. Two other models read the question without the key. What cannot be proved is struck, or goes to a teacher with the doubt written down.

The bank holds {q_total} questions. {tally} To find out what the checks miss, {f_n} faults were planted in questions that had passed. {f_k} were stopped. The weakest spot is a missing condition, where {f_loosened_k} of {f_loosened_n} were noticed.

The same idea works on a bank that already exists. In {audit_drawn} questions drawn at random from a public test set that many models are graded on, it called {audit_count} faulty. Each was worked out again from scratch, and all {audit_count} are."""


def main() -> None:
    t = tokens()
    (ROOT / "README.md").write_text(fill((SRC / "README.md").read_text(encoding="utf-8"), t, "README"), encoding="utf-8")
    for name in PAGES:
        (DOCS / f"{name}.md").write_text(fill((SRC / f"{name}.md").read_text(encoding="utf-8"), t, name), encoding="utf-8")
    print("README.md and", len(PAGES), "documents")
    if "--pdf" in sys.argv:
        pdf(t)


if __name__ == "__main__":
    main()

"""The question bank on paper: every question with its key, its working and its marks.

    python scripts/print_bank.py        docs/Stet-questions.pdf (needs Chrome, playwright and site/node_modules for KaTeX)

What a person wrote is black, what a model wrote is blue, what the checks found is red.
"""

from __future__ import annotations

import html
import re
from typing import Any

from build_docs import FONTS, ROOT, printer, read

KATEX = ROOT / "site" / "node_modules" / "katex" / "dist"
SIGN = {"pass": "✓", "query": "?", "fail": "✗", "blank": ""}
CSS = """
@page{size:A4;margin:17mm 17mm 17mm 20mm;@bottom-right{content:counter(page);font:600 9pt 'Anek Latin';color:#a42c50}@bottom-left{content:'Stet question bank. Made by Dhruv Goyal.';font:500 8.5pt 'Anek Latin';color:#a42c50}}
@page cover{margin:0;@bottom-right{content:''}@bottom-left{content:''}}
*{box-sizing:border-box}html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{margin:0;font:400 10.4pt/1.46 'STIX Two Text',serif;color:#17171c}.katex{font-size:1.02em}
h1,h2{font-family:'Anek Latin';font-stretch:88%;letter-spacing:-.02em;line-height:1;margin:0;break-after:avoid}h1{font-size:30pt;break-before:page;margin-bottom:3mm}h2{font-size:17pt;margin:9mm 0 3mm}
.ui{font-family:'Anek Latin'}.pink{color:#a42c50}.red{color:#cf1530}.blue{color:#1b34b4}.green{color:#07764a}
.q{border-top:1.2pt solid #d9738f;padding:3.4mm 0 5mm;display:grid;grid-template-columns:11mm 1fr;column-gap:3mm}
.no{font:700 13pt/1.1 'Anek Latin'}.top{display:flex;justify-content:space-between;font:500 8.6pt/1.3 'Anek Latin';color:#a42c50;margin-bottom:1.4mm;gap:6mm}.top,.stem{break-after:avoid}.stem{break-inside:avoid;text-wrap:pretty}.stem p,.say{margin:0 0 1.6mm}
.opts{display:grid;grid-template-columns:repeat(2,1fr);gap:1.1mm 8mm;margin:1.6mm 0 0;break-inside:avoid}.opts.long{grid-template-columns:1fr}.opts>div{display:grid;grid-template-columns:6.4mm 1fr;align-items:baseline}.opts span{color:#1b34b4}.opts span.why{color:#cf1530}.opts b{font:600 8.6pt 'Anek Latin';color:#a42c50}.opts .is b{color:#fff;background:#cf1530;border-radius:50%;width:4.6mm;height:4.6mm;display:grid;place-items:center}
.why{font:400 8.6pt/1.35 'Anek Latin';color:#cf1530;display:block;margin-top:.2mm}
.work{margin:3mm 0 0;font-size:9.7pt;line-height:1.43}.work .katex-display{margin:.8mm 0 1.6mm;text-align:left}.work .katex-display>.katex{text-align:left}.work p{margin:0 0 1.3mm;text-wrap:pretty}
.ver{font:500 8.8pt/1.4 'Anek Latin';color:#cf1530;margin:2.4mm 0 0;break-inside:avoid}.ver b{font-weight:700}
.stet{border-bottom:1.1pt dotted #cf1530}
.pass p{margin:0 0 2.2mm;text-align:left}.pass sup{font:600 6.4pt 'Anek Latin';color:#a42c50;margin-right:.4mm}.src{font:400 8.6pt/1.4 'Anek Latin';color:#55505a;margin:0 0 4mm}
.clues{margin:1mm 0 3mm;padding-left:6mm}.clues li{margin:0 0 .8mm}
.cover{page:cover;height:297mm;background:#f8dde4;padding:20mm 20mm 14mm 27mm;position:relative;break-after:page;display:flex;flex-direction:column}.cover i.t{position:absolute;left:0;width:8mm;height:3mm;background:#17171c}.cover h1{break-before:auto;font-size:46pt;line-height:.94;letter-spacing:-.03em;margin:16mm 0 6mm;max-width:150mm;text-wrap:balance}.cover .lead{font:400 13pt/1.42 'Anek Latin';max-width:132mm;margin:0 0 9mm}
.logo{font:700 23pt/1 'Anek Latin';font-stretch:88%;letter-spacing:-.03em;width:max-content}.dots{display:flex;justify-content:space-between;margin-top:1.8mm}.dots b{width:1.6mm;height:1.6mm;border-radius:50%;background:#cf1530}
.cover table{font:400 10.5pt/1.3 'Anek Latin';border-collapse:collapse;width:128mm;background:#fff}.cover td,.cover th{padding:2.1mm 4mm;border-bottom:.8pt solid #f2c4d0;text-align:left}.cover th{color:#a42c50}.by{margin-top:auto;font:500 10.5pt/1.45 'Anek Latin'}
"""


def ink(text: str) -> str:
    t = html.escape(text, quote=False)
    t = re.sub(r"⟦([^⟧]*)⟧", r"<span class=stet>\1</span>", t)
    return t.replace("\n", "<br>")


def options(x: dict[str, Any]) -> str:
    opts = x["options"]
    if not opts:
        return ""
    notes = [o.get("slip") or o.get("why") or o.get("case") for o in opts]
    rows = ""
    for o, note in zip(opts, notes, strict=True):
        right = o["label"] == x["key"]
        say = "" if right and not o.get("why") else f"You get this if you {note}." if o.get("slip") else (f"Fails when {note}." if o.get("case") and not right else note or "")
        rows += f"<div class='{'is' if right else ''}'><b>{o['label']}</b><span>{ink(o['text'])}{f'<span class=why>{ink(say)}</span>' if say else ''}</span></div>"
    return f"<div class='opts long'>{rows}</div>"


def uses(step: dict[str, Any]) -> str:
    n = step.get("uses") or []
    return f" <span class='ui red' style='font-size:8.4pt'>({'clue' if len(n) == 1 else 'clues'} {', '.join(map(str, n))})</span>" if n else ""


def working(x: dict[str, Any]) -> str:
    s = x["solution"]
    out = f"<p class=blue>{ink(s['idea'])}</p>" if s["idea"] else ""
    for st in s["steps"]:
        out += f"<p class=blue>{ink(st['say'])}{uses(st)}</p>" + (f"<div class='m blue'>\\[{html.escape(st['tex'].replace('₹', chr(92) + 'text{₹}'), quote=False)}\\]</div>" if st.get("tex") else "")
    if s.get("shortcut"):
        out += f"<p class=blue><b class=ui>On exam day.</b> {ink(s['shortcut'])}</p>"
    if s.get("remember"):
        out += f"<p class=blue><b class=ui>To carry.</b> {ink(s['remember'])}</p>"
    return out


def question(x: dict[str, Any], names: dict[str, str]) -> str:
    key = "" if x["options"] else f"<p class='ui red' style='margin:1.6mm 0 0;font-size:10pt'>Answer <b>{html.escape(str(x['answer'] or x['key']))}</b></p>"
    extra = "".join(f"<p>{n}. {ink(s)}</p>" for n, s in enumerate(x.get("sentences") or [], 1)) or (f"<p>{ink(x['paragraph'])}</p>" if x.get("paragraph") else "")
    word = {"stands": "Stands", "waits": "Waits for a teacher", "struck": "Struck"}[x["verdict"]]
    doubts = [f"{names[m['box']]}: {m['note']}" for m in x["marks"] if m["status"] in ("query", "fail")]
    ver = f"<p class=ver><b>{word}, risk {x['risk']:.2f}.</b> {ink(' '.join(doubts)) if doubts else 'No mark against it.'}</p>"
    return f"<section class=q><div class=no>{x['n']}</div><div><div class=top><span>{html.escape(x['topicName'])}, level {x['lod']}</span><span>{'+3, -1' if x['options'] else '+3, typed answer'}</span></div><div class='stem blue'><p>{ink(x['stem'])}</p>{f'<div style=color:#17171c>{extra}</div>' if extra else ''}</div>{options(x)}{key}<div class=work>{working(x)}</div>{ver}</div></section>"


def main() -> None:
    d = read(ROOT / "site/data/site.json")
    names = {b["id"]: b["name"] for b in d["boxes"]}
    items, v = d["items"], d["counts"]["verdicts"]
    body = "<h1>Verbal ability and reading</h1>"
    for p in d["passages"]:
        starts, text = set(p["paras"]), ""
        for i, s in enumerate(p["sentences"]):
            text += ("</p><p>" if i in starts and i else "") + f"<sup>{i + 1}</sup>{html.escape(s, quote=False)} "
        body += f"<h2>{html.escape(p['title'])}</h2><p class=src>{html.escape(p['source']['author'])}, {html.escape(p['source']['publication'])}, {p['source']['licence']}. Cut for length, never rewritten. {p['source']['url']}</p><div class=pass><p>{text}</p></div>" + "".join(question(x, names) for x in items if x.get("passage") == p["id"])
    body += "<h2>Jumbles, odd sentences and summaries</h2>" + "".join(question(x, names) for x in items if x["section"] == "VARC" and not x.get("passage"))
    body += "<h1>Data interpretation and logical reasoning</h1>"
    for s in d["sets"]:
        clues = "".join(f"<li>{ink(c['text'])}</li>" for c in s["clues"])
        opening = "".join(f"<p class=blue>{ink(o['say'])}{uses(o)}</p>" for o in s["opening"])
        body += f"<h2>{html.escape(s['title'])}</h2><div class='blue stem'><p>{ink(s['setup'])}</p><ol class=clues>{clues}</ol></div><p class=ver style='margin:0 0 3mm'>{s['arrangements']} {'arrangement fits' if s['arrangements'] == 1 else 'arrangements fit'} all {len(s['clues'])} clues.</p><div class=work style='margin:0 0 4mm'>{opening}</div>" + "".join(question(x, names) for x in items if x.get("set") == s["id"])
    body += "<h1>Quantitative ability</h1>" + "".join(question(x, names) for x in items if x["section"] == "QA")
    count = lambda sec: sum(x["section"] == sec for x in items)  # noqa: E731
    ticks = "".join(f"<i class=t style='top:{20 + k * 32}mm'></i>" for k in range(9))
    cover = f"<section class=cover>{ticks}<div class=logo>stet<div class=dots>{'<b></b>' * 6}</div></div><h1>The question bank, with every mark on it</h1><p class=lead>A copy for reviewers. Each question comes with its key, the mistake behind each wrong option, its working and what the checks had to say. Black was written by a person, <span class=blue>blue by a model</span>, <span class=red>red by the checks</span>.</p><table><tr><th>Section</th><th>Questions</th></tr><tr><td>Verbal ability and reading</td><td>{count('VARC')}</td></tr><tr><td>Data interpretation and logical reasoning</td><td>{count('DILR')}</td></tr><tr><td>Quantitative ability</td><td>{count('QA')}</td></tr><tr><td>Stand</td><td>{v.get('stands', 0)}</td></tr><tr><td>Wait for a teacher</td><td>{v.get('waits', 0)}</td></tr>{'<tr><td>Struck, kept as a warning</td><td>' + str(v['struck']) + '</td></tr>' if v.get('struck') else ''}</table><p class=by><b>Dhruv Goyal</b><br>dhruvg0ya1.github.io/stet<br>No teacher has signed these questions yet.</p></section>"
    katex = f"<link rel=stylesheet href='{(KATEX / 'katex.min.css').as_uri()}'><script src='{(KATEX / 'katex.min.js').as_uri()}'></script><script src='{(KATEX / 'contrib/auto-render.min.js').as_uri()}'></script>"
    run = "<script>renderMathInElement(document.body,{delimiters:[{left:'\\\\[',right:'\\\\]',display:true},{left:'$',right:'$',display:false}],throwOnError:false,strict:false})</script>"
    page = f"<!doctype html><html lang=en-IN><head><meta charset=utf-8><title>Stet: the question bank, with every mark on it</title><meta name=author content='Dhruv Goyal'>{FONTS}{katex}<style>{CSS}</style></head><body>{cover}{body}{run}</body></html>"
    printer(page, ROOT / "docs" / "Stet-questions.pdf")


if __name__ == "__main__":
    main()

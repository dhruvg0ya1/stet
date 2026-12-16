"""Para jumbles, odd sentences and summaries, made from the author's own paragraphs.

python scripts/build_verbal.py [--live]
"""

import argparse
from pathlib import Path

from build_bank import read, save

from stet.checks import check_verbal, verdict
from stet.desk import VERBAL, VERSION, Brief, Outcome, assemble_verbal, prompt, read_verbal, render
from stet.llm import Tape, connect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "bank" / "verbal.json"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--writer", default="claude-cli:claude-opus-5-5")
    a = ap.parse_args()

    def tape(spec: str) -> Tape:
        name = spec.split(":", 1)[1]
        return Tape(ROOT / "runs" / f"va-{name}.jsonl", connect(spec) if a.live else None, name=name)

    writer = tape(a.writer)
    haiku, sonnet = tape("claude-cli:claude-haiku-5-5"), tape("claude-cli:claude-sonnet-5-5")
    rows = []
    for source, prefix, letter in ((s, p, x) for s, p, x in zip([s for s in read(ROOT / "bank" / "sources.json") if s["id"].startswith("va-")], ["va-01", "va-02"], "CA", strict=True)):
        o = Outcome(Brief(prefix, "verbal", source["title"], 2))
        text = "\n\n".join(source["paragraphs"])
        r = writer.ask(render("write_verbal.md", extract=text), VERBAL, prompt("system_write.md"))
        o.spend(r)
        for q in assemble_verbal(prefix, source, r.data, letter):
            read_verbal(q, [haiku, sonnet, haiku], o.spend)
            marks = check_verbal(q, text)
            v = verdict(marks)
            rows.append({**q, "marks": [m.dict() for m in marks], **v, "attempts": 1, "made": {"version": VERSION, "writer": writer.name, "readers": [haiku.name, sonnet.name, haiku.name], "tape": r.key}})
            print(q["id"], q["kind"], q.get("key") or q["answer"], v, [(x["answer"], x.get("rival")) for x in q["evidence"]["readers"]], flush=True)
        print(prefix, o.usage)
    save(OUT, rows)


if __name__ == "__main__":
    main()

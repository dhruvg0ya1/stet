"""Para jumbles, odd sentences and summaries, made from the author's own paragraphs.

python scripts/build_verbal.py [--live] [--only va-01]
"""

import argparse
from pathlib import Path

from build_bank import read, save

from stet.desk import VERSION, write_verbal
from stet.llm import Tape, connect

ROOT = Path(__file__).resolve().parents[1]
OUT, STRUCK = ROOT / "bank" / "verbal.json", ROOT / "bank" / "struck-verbal.json"
JOBS = {"va-01": ("va-a", "C"), "va-02": ("va-b", "A")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--writer", default="claude-cli:claude-opus-5-5")
    a = ap.parse_args()

    def tape(spec: str) -> Tape:
        name = spec.split(":", 1)[1]
        return Tape(ROOT / "runs" / f"va-{name}.jsonl", connect(spec) if a.live else None, name=name)

    writer = tape(a.writer)
    haiku, sonnet = tape("claude-cli:claude-haiku-5-5"), tape("claude-cli:claude-sonnet-5-5")
    readers = [haiku, sonnet, haiku]
    sources = {s["id"]: s for s in read(ROOT / "bank" / "sources.json")}
    done, struck = {q["id"]: q for q in read(OUT)}, read(STRUCK)
    for prefix, (sid, letter) in JOBS.items():
        if a.only and prefix not in a.only:
            continue
        best, lost, usage = write_verbal(prefix, sources[sid], writer, readers, letter)
        made = {"version": VERSION, "writer": writer.name, "readers": [r.name for r in readers], "usd": round(usage["usd"] / 3, 4), "s": round(usage["s"] / 3, 1)}
        for d in best:
            done[d.question["id"]] = {**d.question, "marks": [m.dict() for m in d.marks], **d.verdict, "attempts": 1 + sum(x.question["kind"] == d.question["kind"] for x in lost), "made": {**made, "tape": d.tape}}
            print(d.question["id"], d.question["kind"], d.question.get("key") or d.question["answer"], d.verdict, [x["answer"] for x in d.question["evidence"]["readers"]], flush=True)
        struck = [s for s in struck if not s["question"]["id"].startswith(prefix)] + [{"brief": d.question["id"], "question": d.question, "marks": [m.dict() for m in d.marks], **d.verdict} for d in lost]
        print(prefix, usage)
    save(OUT, [done[k] for k in sorted(done)])
    save(STRUCK, struck)


if __name__ == "__main__":
    main()

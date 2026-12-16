"""Writes the Quant questions: one brief in, one verdict out.

    python scripts/build_bank.py --live                writes every brief that has no question yet
    python scripts/build_bank.py --live --only qa-07   one brief

Every attempt is kept. Questions that stand or wait go to bank/qa.json, attempts that were struck go to bank/struck.json.
"""

import argparse
import json
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from stet.clones import Bank
from stet.desk import VERSION, Brief, write_maths
from stet.llm import Tape, connect
from stet.shelf import ready

ROOT = Path(__file__).resolve().parents[1]
QA, STRUCK = ROOT / "bank" / "qa.json", ROOT / "bank" / "struck.json"


def read(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def save(path: Path, rows: list[dict]) -> None:
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--writer", default="claude-cli:claude-sonnet-5-5")
    ap.add_argument("--readers", nargs="*", default=["claude-cli:claude-haiku-5-5", "claude-cli:claude-sonnet-5-5"])
    ap.add_argument("--at-once", type=int, default=4)
    ap.add_argument("--insist", action="store_true", help="send a question back if it reads easier than the brief asked for")
    a = ap.parse_args()

    def tape(spec: str) -> Tape:
        name = spec.split(":", 1)[1]
        return Tape(ROOT / "runs" / f"qa-{name}.jsonl", connect(spec) if a.live else None, name=name)

    writer, readers = tape(a.writer), [tape(r) for r in a.readers]
    shelf = ready()
    briefs = [Brief(*b) for b in json.loads((ROOT / "evals" / "briefs.json").read_text(encoding="utf-8"))]
    done, struck = {q["id"]: q for q in read(QA)}, read(STRUCK)
    todo = [b for b in briefs if (b.id in a.only if a.only else b.id not in done)]
    mcq = [b.id for b in briefs if b.format == "mcq"]
    letters = {i: "CADBDBAC"[n % 8] for n, i in enumerate(mcq)}
    lock = threading.Lock()

    def one(b: Brief) -> None:
        with lock:
            others = [q for q in done.values() if q["id"] != b.id]
        bank = Bank(Bank.entry(q) for q in others)
        cards = shelf.find(f"{b.topic.replace('-', ' ')} {b.skill}", k=4, topic=b.topic)
        avoid = "\n".join(f"- {q['skill']}" for q in others if q["topic"] == b.topic)
        try:
            o = write_maths(b, writer, readers, bank, "\n".join(c.brief() for c in cards), avoid, letter=letters.get(b.id), insist=a.insist)
        except Exception:  # noqa: BLE001
            print(b.id, "CRASHED", traceback.format_exc()[-600:], flush=True)
            return
        with lock:
            struck[:] = [s for s in struck if s["brief"] != b.id]
            for n, d in enumerate(o.attempts, 1):
                row = {"brief": b.id, "attempt": n, "question": d.question, "marks": [m.dict() for m in d.marks], **d.verdict}
                if d is o.final and d.verdict["verdict"] != "struck":
                    done[b.id] = {**d.question, "marks": row["marks"], **d.verdict, "attempts": n, "made": {"version": VERSION, "writer": writer.name, "readers": [r.name for r in readers], "shelf": [c.id for c in cards], "tape": d.tape, **o.usage}}
                else:
                    struck.append(row)
            save(QA, sorted(done.values(), key=lambda q: q["id"]))
            save(STRUCK, sorted(struck, key=lambda s: (s["brief"], s["attempt"])))
        f = o.final
        print(b.id, f"L{b.lod}", len(o.attempts), f.verdict if f else o.problem, f"${o.usage['usd']:.3f}", f"{o.usage['s']:.0f}s", flush=True)

    with ThreadPoolExecutor(a.at_once) as ex:
        list(ex.map(one, todo))
    print("bank", len(done), "struck attempts", len(struck))


if __name__ == "__main__":
    main()

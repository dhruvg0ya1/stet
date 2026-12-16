"""Writes the logic sets. Same idea as build_bank.py, one set at a time.

python scripts/build_sets.py [--live] [--only dilr-02]
"""

import argparse
import json
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from build_bank import read, save

from stet.clones import Bank
from stet.desk import VERSION, Brief, write_puzzle
from stet.llm import Tape, connect
from stet.shelf import ready

ROOT = Path(__file__).resolve().parents[1]
OUT, STRUCK = ROOT / "bank" / "dilr.json", ROOT / "bank" / "struck-sets.json"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--writer", default="claude-cli:claude-opus-5-5")
    ap.add_argument("--readers", nargs="*", default=["claude-cli:claude-haiku-5-5", "claude-cli:claude-sonnet-5-5"])
    ap.add_argument("--at-once", type=int, default=3)
    a = ap.parse_args()

    def tape(spec: str) -> Tape:
        name = spec.split(":", 1)[1]
        return Tape(ROOT / "runs" / f"dilr-{name}.jsonl", connect(spec) if a.live else None, name=name)

    writer, readers = tape(a.writer), [tape(r) for r in a.readers]
    shelf = ready()
    briefs = [Brief(i, t, s, lod) for i, t, s, lod in json.loads((ROOT / "evals" / "briefs-sets.json").read_text(encoding="utf-8"))]
    done, struck = {q["id"]: q for q in read(OUT)}, read(STRUCK)
    lock = threading.Lock()
    order = ["BDAC", "CABD", "DBCA", "ACDB", "BCAD", "DABC"]

    def one(nb: tuple[int, Brief]) -> None:
        n, b = nb
        cards = shelf.find(f"{b.topic.replace('-', ' ')} {b.skill}", k=3, topic="logic")
        try:
            drafts, usage, problem = write_puzzle(b, writer, readers, Bank(), "\n".join(c.brief() for c in cards), letters=order[n % len(order)])
        except Exception:  # noqa: BLE001
            print(b.id, "CRASHED", traceback.format_exc()[-800:], flush=True)
            return
        with lock:
            struck[:] = [s for s in struck if s["brief"] != b.id]
            for k, d in enumerate(drafts, 1):
                for q, row, v in zip(d.item["questions"], d.rows, d.verdicts, strict=True):
                    q.update(marks=[m.dict() for m in row], **v)
                last = d is drafts[-1]
                if last and not any(v["verdict"] == "struck" for v in d.verdicts):
                    done[b.id] = {**d.item, "attempts": k, "made": {"version": VERSION, "writer": writer.name, "readers": [r.name for r in readers], "shelf": [c.id for c in cards], "tape": d.tape, **usage}}
                else:
                    struck.append({"brief": b.id, "attempt": k, "set": d.item})
            save(OUT, sorted(done.values(), key=lambda q: q["id"]))
            save(STRUCK, sorted(struck, key=lambda s: (s["brief"], s["attempt"])))
        words = [" ".join(v["verdict"] + ("" if v["verdict"] == "stands" else ":" + "+".join(v["because"])) for v in d.verdicts) for d in drafts]
        print(b.id, len(drafts), words, problem, f"${usage['usd']:.2f}", f"{usage['s']:.0f}s", flush=True)

    todo = [(n, b) for n, b in enumerate(briefs) if (b.id in a.only if a.only else b.id not in done)]
    with ThreadPoolExecutor(a.at_once) as ex:
        list(ex.map(one, todo))
    print("sets", len(done), "struck attempts", len(struck))


if __name__ == "__main__":
    main()

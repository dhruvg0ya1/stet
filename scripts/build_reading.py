"""Writes the reading passages and their questions.

python scripts/build_reading.py [--live] [--only rc-01]
"""

import argparse
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from build_bank import read, save

from stet.clones import Bank
from stet.desk import VERSION, Brief, leak, write_reading
from stet.llm import Tape, connect
from stet.shelf import ready

ROOT = Path(__file__).resolve().parents[1]
OUT, STRUCK = ROOT / "bank" / "varc.json", ROOT / "bank" / "struck-reading.json"
BRIEFS = {"rc-01": (2, "CADB"), "rc-02": (3, "BDAC"), "rc-03": (3, "DBCA")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--writer", default="claude-cli:claude-opus-5-5")
    ap.add_argument("--readers", nargs="*", default=["claude-cli:claude-haiku-5-5", "claude-cli:claude-sonnet-5-5"])
    ap.add_argument("--guesser", default="claude-sonnet-5-5", help="who chooses the wrong options by guessing without the passage")
    ap.add_argument("--at-once", type=int, default=2)
    a = ap.parse_args()

    def tape(spec: str) -> Tape:
        name = spec.split(":", 1)[1]
        return Tape(ROOT / "runs" / f"rc-{name}.jsonl", connect(spec) if a.live else None, name=name)

    writer, readers = tape(a.writer), [tape(r) for r in a.readers]
    shelf = ready()
    sources = {s["id"]: s for s in read(ROOT / "bank" / "sources.json")}
    done, struck = {q["id"]: q for q in read(OUT)}, read(STRUCK)
    lock = threading.Lock()

    def one(rid: str) -> None:
        lod, letters = BRIEFS[rid]
        b = Brief(rid, "reading-comprehension", sources[rid]["title"], lod)
        cards = [c for c in shelf.cards if c.topic == "reading" and c.id.startswith("rc-")]
        try:
            drafts, usage, problem = write_reading(b, sources[rid], writer, readers, next(r for r in readers if r.name == a.guesser), Bank(), "\n".join(c.brief() for c in cards), letters=letters, sents=(done.get(rid) or {}).get("sentences"), paras=(done.get(rid) or {}).get("paras"))
        except Exception:  # noqa: BLE001
            print(rid, "CRASHED", traceback.format_exc()[-800:], flush=True)
            return
        with lock:
            struck[:] = [s for s in struck if s["brief"] != rid]
            for k, d in enumerate(drafts, 1):
                for q, row, v in zip(d.item["questions"], d.rows, d.verdicts, strict=True):
                    q.update(marks=[m.dict() for m in row], **v)
                if d is drafts[-1]:
                    done[rid] = {**d.item, "attempts": k - 1, "made": {"version": VERSION, "writer": writer.name, "readers": [r.name for r in readers], "shelf": [c.id for c in cards], **usage}}
                else:
                    struck.append({"brief": rid, "attempt": k, "set": d.item})
            save(OUT, sorted(done.values(), key=lambda q: q["id"]))
            save(STRUCK, sorted(struck, key=lambda s: (s["brief"], s["attempt"])))
        words = [" ".join(v["verdict"] + ("" if v["verdict"] == "stands" else ":" + "+".join(v["because"])) for v in d.verdicts) for d in drafts]
        print(rid, len(drafts), words, [[round(leak(q), 2) for q in d.item["questions"]] for d in drafts], problem, f"${usage['usd']:.2f}", f"{usage['s']:.0f}s", flush=True)

    todo = [r for r in BRIEFS if (r in a.only if a.only else r not in done)]
    with ThreadPoolExecutor(a.at_once) as ex:
        list(ex.map(one, todo))
    print("passages", len(done))


if __name__ == "__main__":
    main()

"""Asks a second model for its own proof of every Quant question, from the printed words alone.

python scripts/prove_again.py [--live] [--again]
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from build_bank import read, save

from stet.desk import second_proof
from stet.llm import Tape, connect

ROOT = Path(__file__).resolve().parents[1]
NAME = "claude-sonnet-5-5"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--again", action="store_true", help="also those that have one")
    a = ap.parse_args()
    prover = Tape(ROOT / "runs" / f"qa-{NAME}.jsonl", connect(f"claude-cli:{NAME}") if a.live else None, name=NAME)
    qa = read(ROOT / "bank" / "qa.json")

    def one(q: dict) -> None:
        if a.again or not q["evidence"].get("second_proof") or q["evidence"]["second_proof"].get("problem"):
            try:
                q["evidence"]["second_proof"] = second_proof(q, prover)
            except Exception as e:  # noqa: BLE001
                print(q["id"], type(e).__name__, str(e)[:120])
                return
        t = q["evidence"]["second_proof"]
        print(q["id"], "agrees" if t.get("agrees") and t.get("count") == 1 else t, flush=True)

    with ThreadPoolExecutor(5) as ex:
        list(ex.map(one, qa))
    save(ROOT / "bank" / "qa.json", qa)
    got = [q["evidence"].get("second_proof") or {} for q in qa]
    print("agree", sum(bool(t.get("agrees") and t.get("count") == 1) for t in got), "more than one", sum((t.get("count") or 0) > 1 for t in got), "another answer", sum(t.get("count") == 1 and not t.get("agrees") for t in got), "did not run", sum("problem" in t or not t for t in got), "of", len(qa))


if __name__ == "__main__":
    main()

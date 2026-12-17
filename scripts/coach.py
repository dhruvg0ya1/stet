"""A coach reads every Quant solution, and the ones marked down go back to the writer with the coach's note.

    python scripts/coach.py [--live] [--only qa-36]

A new solution is kept if every line of it holds and the coach scores it at least as high. Only the explanation changes: the question,
its options and its proof stay as they were. Scores before and after are in evals/results/coach.json. The coach had a hand in this, so
its scores are not the evidence that it helped. For that see evals/judges.py pairs.
"""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from build_bank import read, save

from stet.checks import maths_working
from stet.desk import explain_again, render
from stet.llm import Tape, connect, plain

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evals"))
from judges import SCORE, sheet  # noqa: E402

COACH, WRITER = "claude-sonnet-5-5", "claude-opus-5-5"
SYSTEM = "You coach students for the CAT and you are hard to please."


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--rounds", type=int, default=2)
    a = ap.parse_args()
    live = lambda n: connect(f"claude-cli:{n}") if a.live else None  # noqa: E731
    coach = Tape(ROOT / "runs" / f"eval-{COACH}.jsonl", live(COACH), name=COACH)
    writer = Tape(ROOT / "runs" / f"qa-{WRITER}.jsonl", live(WRITER), name=WRITER)
    qa = read(ROOT / "bank" / "qa.json")
    rows = {r["id"]: r for r in read(ROOT / "evals" / "results" / "coach.json")}

    def score(q: dict) -> tuple[int, str]:
        text, _, sol = sheet(q)
        d = plain(coach.ask(render("judge_explanation.md", question=text, solution=sol), SCORE, SYSTEM).data)
        return d["score"], d["why"]

    def one(i: int) -> None:
        q = qa[i]
        if a.only and q["id"] not in a.only:
            return
        try:
            first = old = score(q)
            for _ in range(a.rounds):
                if old[0] == 4:
                    break
                new, key = explain_again(q, old[1], writer)
                m = maths_working(new)
                if m.status != "pass":
                    print(q["id"], "kept the old one:", m.note, flush=True)
                    old = (old[0], f"{old[1]} Also, the last rewrite failed a check: {m.note}")
                    continue
                now = score(new)
                if now[0] >= old[0]:
                    new["made"]["solution_tape"] = [*(q["made"].get("solution_tape") or []), key]
                    before.setdefault(i, q["solution"])
                    q, old = new, now
            qa[i] = q
            rows[q["id"]] = {"id": q["id"], "before": first[0], "after": old[0], "note": first[1], **({"old": before[i]} if i in before else {})}
            print(q["id"], first[0], "->", old[0], flush=True)
        except Exception as e:  # noqa: BLE001
            print(q["id"], type(e).__name__, str(e)[:160], flush=True)

    before: dict[int, dict] = {}
    with ThreadPoolExecutor(5) as ex:
        list(ex.map(one, range(len(qa))))
    save(ROOT / "bank" / "qa.json", qa)
    save(ROOT / "evals" / "results" / "coach.json", [rows[k] for k in sorted(rows)])
    got = list(rows.values())
    print({f"before {s}": sum(r["before"] == s for r in got) for s in range(5)}, {f"after {s}": sum(r["after"] == s for r in got) for s in range(5)})


if __name__ == "__main__":
    main()

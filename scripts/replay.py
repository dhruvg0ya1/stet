"""Builds the whole bank a second time from what the models said, and compares. No key, no network.

    python scripts/replay.py            every question, from the taped replies
    python scripts/replay.py --link     also writes down which reply each question came from (after new questions are written)

Each question remembers the tape entry its writer's reply is stored under. The reply is put back together, the blind readings are
looked up by their exact prompts, the checks run again, and the result has to equal what is in the bank.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from build_bank import read, save

from stet.desk import (
    Brief,
    Outcome,
    assemble,
    assemble_puzzle,
    assemble_reading,
    assemble_verbal,
    put_key_at,
    put_solution,
    read_by_all,
    read_passage,
    read_set,
    read_verbal,
    translate_again,
)
from stet.llm import ModelError, Tape

ROOT = Path(__file__).resolve().parents[1]
BANK, RUNS = ROOT / "bank", ROOT / "runs"
LATER = {"marks", "verdict", "risk", "because", "evidence", "cut", "made", "attempts", "translation", "doubts", "arrangements", "clue_worth", "unread", "from"}


def core(v: Any) -> Any:
    """What the writer is answerable for: everything the checks and the readers did not add."""
    if isinstance(v, dict):
        return {k: core(x) for k, x in v.items() if k not in LATER}
    return [core(x) for x in v] if isinstance(v, list | tuple) else v


def tape(prefix: str, name: str) -> Tape:
    return Tape(RUNS / f"{prefix}-{name}.jsonl", None, name=name)


def rows(t: Tape) -> dict[str, dict[str, Any]]:
    return t._seen


def rebuild(kind: str, item: dict[str, Any], data: dict[str, Any], sources: dict[str, Any], replies: dict[str, Any]) -> Any:
    if kind == "qa":
        q = assemble(Brief(item["id"], item["topic"], item["skill"], item["lod"], item["format"]), data)
        q = put_key_at(q, item["key"]) if item.get("key") else q
        for again in item["made"].get("solution_tape") or []:  # the coach sent the explanation back, so it comes from other replies
            q = put_solution(q, rows(tape("qa", "claude-opus-5-5"))[again]["data"])
        return q
    if kind == "dilr":
        return assemble_puzzle(Brief(item["id"], item["topic"], item["skill"], item["lod"]), data, "".join(q["key"] for q in item["questions"] if q.get("key")) or "A")
    if kind == "rc":  # each question may come from a different draft
        b, letters, out = Brief(item["id"], item["topic"], item["title"], item["lod"]), "".join(q["key"] for q in item["questions"]), None
        for i, q in enumerate(item["questions"]):
            kept = [{"right": 0, "wrong": [0, 1, 2]} for _ in item["questions"]]
            kept[i] = q["from"]
            one = assemble_reading(b, sources[item["id"]], item["sentences"], item["paras"], replies[q["from"]["tape"]]["data"], letters, kept)
            out = out or {**one, "cards": [], "questions": []}
            out["questions"].append(one["questions"][i])
        return out
    raise ValueError(kind)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--link", action="store_true")
    a = ap.parse_args()
    sources = {s["id"]: s for s in read(BANK / "sources.json")}
    wrong: list[str] = []
    good = total = unread = 0
    for kind, name in (("qa", "qa.json"), ("dilr", "dilr.json"), ("rc", "varc.json"), ("va", "verbal.json")):
        bank = read(BANK / name)
        for item in bank:
            total += 1
            replies = rows(tape(kind, item["made"]["writer"]))
            named = item["made"].get("tape")
            tries = [""] if kind == "rc" else [named] if named and not a.link else list(replies)
            found = None
            for key in tries:
                data = replies.get(key, {}).get("data")
                try:
                    if kind == "va":
                        p = item["id"][:5]
                        ok = any(core(json.loads(json.dumps(x))) == core(item) for x in assemble_verbal(p, sources["va-a" if p == "va-01" else "va-b"], data, {"va-01": "C", "va-02": "A"}[p]))
                    else:
                        ok = core(json.loads(json.dumps(rebuild(kind, item, data, sources, replies)))) == core(item)
                except (KeyError, ValueError, IndexError, TypeError, StopIteration):
                    continue
                if ok:
                    found = key
                    break
            if found is None:
                wrong.append(f"{item['id']}: no reply on the tape makes this question")
                continue
            if a.link and kind != "rc":
                item["made"]["tape"] = found
            good += 1
            copy = json.loads(json.dumps(item))
            readers = [tape(kind, n) for n in item["made"]["readers"]]
            o = Outcome(Brief(item["id"], item["topic"], "", item["lod"]))
            try:
                if kind == "qa":
                    read_by_all(copy, readers, o.spend)
                    if any("error" in r for r in copy["evidence"]["readers"]):
                        raise ModelError("not on the tape")
                elif kind == "dilr":
                    copy.pop("unread", None)
                    read_set(copy, readers, o.spend)
                    if copy.get("unread"):
                        raise ModelError(copy["unread"][0])
                    translate_again(copy, readers[-1], o.spend)
                elif kind == "rc":
                    read_passage(copy, readers, next(r for r in readers if r.name == item["questions"][0]["evidence"]["closed_book"]["model"]), o.spend)
                else:
                    read_verbal(copy, readers, o.spend)
            except ModelError as e:
                unread += 1
                wrong.append(f"{item['id']}: a blind reading is missing ({str(e)[:70]})")
        if a.link:
            save(BANK / name, bank)
    print(f"{good} of {total} items come out of the tape as they are in the bank. {total - unread - (total - good)} have every blind reading on tape too.")
    for w in wrong:
        print("  ", w)
    sys.exit(bool(wrong))


if __name__ == "__main__":
    main()

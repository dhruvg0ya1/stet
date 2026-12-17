"""A third program for every Quant question, written by a model from another lab.

The first proof and the second come from one family of models, and a family can share a blind spot. So GPT-OSS 20B, which had no part in
the bank, gets the printed question and the same instructions as the second author. If its program will not run, it is shown the error and
has one more try. It runs on free GitHub machines (.github/workflows/outside-proofs.yml), so this needs no key.

    python evals/outside_proof.py ask --shard 1/5 --out proofs-1.json      needs Ollama
    python evals/outside_proof.py score parts                              runs the programs and compares them with the keys
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.request
from pathlib import Path
from typing import Any

from common import BANK, RESULTS, exam_items, read, save, stamp

from stet import exact
from stet.desk import PROVER, as_exam, code, render
from stet.question import values
from stet.sandbox import call

MODEL = "gpt-oss:20b"
OUT = RESULTS / "outside-proofs.json"
FORM = '\n\nFinish with the whole program in one ```python block. Nothing after it.'


def program(text: str) -> str:
    """The last block of code in the reply."""
    blocks = re.findall(r"```(?:python)?\s*\n(.*?)```", text, re.S)
    return code(blocks[-1].strip()) if blocks else ""


def attempt(proof: str) -> tuple[list[Any], str]:
    """What the program finds, and what went wrong if it did not run."""
    if not proof:
        return [], "there was no program in the reply"
    try:
        got = call(proof, {}, seconds=8.0)
    except Exception as e:  # noqa: BLE001 - a program that does not run tells us nothing about the question
        return [], f"{type(e).__name__}: {e}"[:200]
    return exact.distinct(got if isinstance(got, list) else [got]), ""


def chat(host: str, messages: list[dict[str, str]], limit: int, seed: int) -> dict[str, Any]:
    body = {"model": MODEL, "stream": False, "think": True, "messages": messages, "options": {"temperature": 0.4, "seed": seed, "num_predict": limit, "num_ctx": limit + 5000}}
    req = urllib.request.Request(f"{host}/api/chat", json.dumps(body).encode(), {"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=3 * 3600) as r:
        return json.loads(r.read())


def ask(shard: str, out: Path, host: str, limit: int) -> None:
    k, n = map(int, shard.split("/"))
    now = {x["id"]: stamp(x) for x in exam_items()}
    rows: list[dict[str, Any]] = []
    for q in read(BANK / "qa.json")[k - 1 :: n]:
        talk = [{"role": "system", "content": PROVER}, {"role": "user", "content": render("prove_again.md", question=as_exam(q)) + FORM}]
        for t in (1, 2):
            try:
                said = chat(host, talk, limit, 10 * t)["message"]["content"]
            except Exception as e:  # noqa: BLE001 - one lost answer should not lose the shard
                said = f"(no reply: {type(e).__name__})"
            proof = program(said)
            found, wrong = attempt(proof)
            rows = [r for r in rows if r["id"] != q["id"]] + [{"id": q["id"], "q": now[q["id"]], "model": MODEL, "tries": t, "proof": proof}]
            save(out, rows)
            print(q["id"], t, wrong or [exact.show(v) for v in found[:6]], flush=True)
            if not wrong:
                break
            talk += [{"role": "assistant", "content": said or "(nothing)"}, {"role": "user", "content": f"That program did not run: {wrong}\nMend it. Remember that nothing can be imported and that answer() returns a list.{FORM}"}]


def score(parts: list[str]) -> None:
    qa = {q["id"]: q for q in read(BANK / "qa.json")}
    now = {x["id"]: stamp(x) for x in exam_items()}
    rows = {r["id"]: r for r in [*read(OUT), *[r for d in parts for f in sorted(Path(d).rglob("*.json")) for r in read(f)]] if now.get(r["id"]) == r["q"]}
    for i, r in rows.items():
        found, wrong = attempt(r["proof"])
        key = values(qa[i])["answer"]
        r.update(found=[exact.show(v) for v in found[:8]], count=len(found), agrees=any(exact.same(v, key) for v in found), problem=wrong, key=exact.show(key))
        print(i, "agrees" if r["agrees"] and r["count"] == 1 else wrong or f"{r['found']} against {r['key']}")
    save(OUT, [rows[i] for i in sorted(rows)])
    alone = sum(r["agrees"] and r["count"] == 1 for r in rows.values())
    print(alone, "of", len(qa), "reach the key and nothing else;", sum(bool(r["problem"]) for r in rows.values()), "did not run;", len(qa) - len(rows), "not asked")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["ask", "score"])
    ap.add_argument("parts", nargs="*")
    ap.add_argument("--shard", default="1/1")
    ap.add_argument("--out", default="proofs.json")
    ap.add_argument("--limit", type=int, default=12000)
    ap.add_argument("--host", default="http://localhost:11434")
    a = ap.parse_args()
    if a.what == "ask":
        ask(a.shard, Path(a.out), a.host, a.limit)
    else:
        score(a.parts)


if __name__ == "__main__":
    main()

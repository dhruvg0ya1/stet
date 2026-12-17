"""Open-weights models sit the paper.

They run on a free GitHub runner through Ollama, so anyone can repeat this without a key. They come from other labs than the
models that wrote and checked the questions, and nothing they say feeds back into the bank. Two uses:

  examiner   the strongest one that fits answers every question once. Does it get the key?
  students   weaker ones sit it too. A question that fewer of them solve is a harder question.

    python evals/open_panel.py --model qwen3.5:9b --shard 1/10 --out panel.json
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.request
from pathlib import Path
from typing import Any

from common import RESULTS, ROOT, exam_items, read, sheet, stamp

from stet import exact

ASK = {
    "mcq": "\n\nWork it out, then finish with one line in exactly this form:\nANSWER: <letter>",
    "tita": "\n\nWork it out, then finish with one line in exactly this form:\nANSWER: <number>",
}


def ollama(model: str, prompt: str, seed: int, think: bool, limit: int, host: str) -> dict[str, Any]:
    body = {"model": model, "stream": False, "think": think, "messages": [{"role": "user", "content": prompt}], "options": {"temperature": 0.6, "seed": seed, "num_predict": limit, "num_ctx": limit + 3000}}
    req = urllib.request.Request(f"{host}/api/chat", json.dumps(body).encode(), {"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=3 * 3600) as r:  # a long answer on a slow runner takes over an hour
        return json.loads(r.read())


def settled(r: dict[str, Any], limit: int) -> bool:
    """True when asking again would add nothing: the answer was finished, or it was cut off with at least as much room as now."""
    if r.get("error"):
        return False
    return r.get("stopped") != "length" or r.get("limit", 0) >= limit


def verdict(text: str, item: dict[str, Any]) -> tuple[str, bool]:
    found = re.findall(r"ANSWER:\s*\**\s*([^\n*]+)", text)
    got = found[-1].strip().strip(".*$ ") if found else ""
    if item.get("ask"):  # a question about a question: evals/second_family.py reads the line itself
        return got[:200], got.lower().startswith(item["key"].lower())
    if item["options"]:
        m = re.match(r"\(?([A-E])\b", got)
        return (m[1] if m else got[:12]), bool(m and m[1] == item["key"])
    v = exact.read_value(got)
    return got[:24], v is not None and exact.same(v, exact.read_value(str(item["key"])))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--shard", default="1/1")
    ap.add_argument("--times", type=int, default=1)
    ap.add_argument("--think", action="store_true")
    ap.add_argument("--limit", type=int, default=6000)
    ap.add_argument("--items", default="", help="a JSON file of items instead of the bank")
    ap.add_argument("--tag", default="", help="leave out what this results file already answers")
    ap.add_argument("--minutes", type=float, default=320)
    ap.add_argument("--host", default="http://localhost:11434")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    k, n = map(int, a.shard.split("/"))
    items = read(ROOT / a.items) if a.items else exam_items()
    known = {(r["id"], r["try"], r.get("q")) for r in read(RESULTS / f"open-panel-{a.tag}.json") if r["model"] == a.model and settled(r, a.limit)} if a.tag else set()
    todo = [x for x in items if any((x["id"], t, stamp(x)) not in known for t in range(a.times))]
    mine = [x for i, x in enumerate(todo) if i % n == k - 1]
    print(len(todo), "to do,", len(mine), "here", flush=True)
    rows, start = [], time.time()
    for item in mine:
        for t in range(a.times):
            if time.time() - start > a.minutes * 60:
                break
            began = time.time()
            try:
                d = ollama(a.model, item.get("ask") or sheet(item) + ASK["mcq" if item["options"] else "tita"], 100 + t, a.think, a.limit, a.host)
                got, ok = verdict(d["message"]["content"], item)
                rows.append({"id": item["id"], "q": stamp(item), "limit": a.limit, "model": a.model, "try": t, "answer": got, "right": ok, "tokens": d.get("eval_count", 0), "s": round(time.time() - began, 1), "stopped": d.get("done_reason")})
            except Exception as e:  # noqa: BLE001 - one lost answer should not lose the shard
                rows.append({"id": item["id"], "q": stamp(item), "limit": a.limit, "model": a.model, "try": t, "answer": "", "right": False, "error": f"{type(e).__name__}: {e}"[:160]})
            print(rows[-1], flush=True)
            Path(a.out).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

"""New searches for every card, written by a small open model from another lab.

The first searches showed what the shelf was missing, so they cannot also show that the cure works. These were written after the cure, by
a model that had no part in it and was shown only the card as it was before. Needs Ollama; runs on a free GitHub machine.

    python evals/fresh_queries.py [--model gemma4:e4b]
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

from common import RESULTS, read, save

from stet.shelf import load

OUT = RESULTS / "queries-fresh.json"
SHAPE = {"type": "object", "properties": {"doubt": {"type": "string"}, "problem": {"type": "string"}}, "required": ["doubt", "problem"]}
ASK = """Below is a reference card from a CAT question bank. Write two searches that ought to find it.

- "doubt": how a student would ask about it, in their own words, without the card's title or its technical name. One sentence. Plain, a little vague, the way people type.
- "problem": a short exam question whose solution needs exactly this card. Do not name the method. One or two sentences with numbers.

Do not copy phrases from the card.

CARD
{title}. {says}"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemma4:e4b")
    ap.add_argument("--host", default="http://localhost:11434")
    a = ap.parse_args()
    rows = read(OUT)
    have = {r["card"] for r in rows}
    for n, c in enumerate(load()):
        if c.id in have:
            continue
        body = {"model": a.model, "stream": False, "think": False, "format": SHAPE, "messages": [{"role": "user", "content": ASK.format(title=c.title, says=c.says)}], "options": {"temperature": 0.7, "seed": n, "num_predict": 600, "num_ctx": 2048}}
        req = urllib.request.Request(f"{a.host}/api/chat", json.dumps(body).encode(), {"content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=1800) as r:
            got = json.loads(json.loads(r.read())["message"]["content"])
        rows += [{"card": c.id, "kind": k, "text": " ".join(got[k].split()), "by": a.model} for k in ("doubt", "problem")]
        print(c.id, "|", rows[-2]["text"][:110], "|", rows[-1]["text"][:110], flush=True)
        save(Path(OUT), rows)
    print(len(rows), "searches")


if __name__ == "__main__":
    main()

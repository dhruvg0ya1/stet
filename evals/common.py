"""Shared bits for the evaluation scripts."""

from __future__ import annotations

import hashlib
import json
import math
import random
from pathlib import Path
from typing import Any

from stet.desk import question_text, set_text
from stet.question import LABELS, printed

ROOT = Path(__file__).resolve().parents[1]
BANK, RESULTS = ROOT / "bank", ROOT / "evals" / "results"


def read(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).exists() else []


def save(path: Path, data: Any) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def exam_items(bank: Path = BANK) -> list[dict[str, Any]]:
    """Every question of the bank as a candidate sees it, with the key kept apart."""
    out = []
    for q in read(bank / "qa.json"):
        p = printed(q)
        opts = [o["text"] for o in p.get("options") or []]
        out.append({"id": q["id"], "section": "QA", "lod": q["lod"], "text": p["stem"], "options": opts, "key": q.get("key") or p["answer_text"], "right": p["answer_text"]})
    for s in read(bank / "dilr.json"):
        for q in s["questions"]:
            opts = [o["text"] for o in q.get("options") or []]
            out.append({"id": q["id"], "section": "DILR", "lod": q["lod"], "text": set_text(s) + "\n\n" + q["stem"], "options": opts, "key": q.get("key") or str(q["answer"]), "right": None})
    for s in read(bank / "varc.json"):
        if not s.get("questions"):
            continue
        passage = "\n\n".join(_paras(s))
        for q in s["questions"]:
            out.append({"id": q["id"], "section": "VARC", "lod": q["lod"], "text": passage + "\n\n" + q["stem"], "options": [o["text"] for o in q["options"]], "key": q["key"], "right": None})
    return out


def _paras(s: dict[str, Any]) -> list[str]:
    starts = [*s.get("paras", [0]), len(s["sentences"])]
    return [" ".join(s["sentences"][a:b]) for a, b in zip(starts, starts[1:], strict=False)]


def sheet(item: dict[str, Any]) -> str:
    return item["text"] + "\n" + "\n".join(f"{LABELS[i]}. {o}" for i, o in enumerate(item["options"]))


def stamp(item: dict[str, Any]) -> str:
    """Changes when the question does, so an answer to an old wording is never counted for a new one."""
    return hashlib.sha1((item.get("ask") or sheet(item)).encode() + str(item["key"]).encode()).hexdigest()[:10]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval for a share. Behaves at 0 and 100%, where the usual one does not."""
    if not n:
        return (0.0, 1.0)
    p = k / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (round(max(0.0, mid - half), 4), round(min(1.0, mid + half), 4))


def share(k: int, n: int) -> dict[str, Any]:
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "share": round(k / n, 4) if n else None, "low": lo, "high": hi}


def kappa(a: list[int], b: list[int], levels: tuple[int, ...] = (1, 2, 3)) -> float:
    """Quadratic weighted kappa: agreement on an ordered scale, with chance taken out."""
    n = len(a)
    if not n:
        return 0.0
    span = (len(levels) - 1) ** 2
    obs = sum((x - y) ** 2 for x, y in zip(a, b, strict=True)) / span / n
    exp = sum((x - y) ** 2 * a.count(x) * b.count(y) for x in levels for y in levels) / span / n / n
    return round(1 - obs / exp, 4) if exp else 1.0


def spearman(a: list[float], b: list[float]) -> float:
    def ranks(v: list[float]) -> list[float]:
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2
            i = j + 1
        return r

    x, y = ranks(a), ranks(b)
    mx, my = sum(x) / len(x), sum(y) / len(y)
    num = sum((p - mx) * (q - my) for p, q in zip(x, y, strict=True))
    den = math.sqrt(sum((p - mx) ** 2 for p in x) * sum((q - my) ** 2 for q in y))
    return round(num / den, 4) if den else 0.0


def sample(rows: list[Any], n: int, seed: int = 11) -> list[Any]:
    return random.Random(seed).sample(rows, min(n, len(rows)))


__all__ = ["BANK", "RESULTS", "ROOT", "exam_items", "kappa", "printed", "question_text", "read", "sample", "save", "share", "sheet", "spearman", "wilson"]

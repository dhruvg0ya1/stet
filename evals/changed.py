"""Which exam items are new since a commit, so the open panel only sits those.

python evals/changed.py 2aad9b1 [qa dilr rc]      writes evals/results/panel-changed.json
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from common import RESULTS, ROOT, exam_items, save, stamp


def main() -> None:
    with tempfile.TemporaryDirectory() as d:
        for f in ("qa.json", "dilr.json", "varc.json", "verbal.json"):
            Path(d, f).write_text(subprocess.run(["git", "show", f"{sys.argv[1]}:bank/{f}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout, encoding="utf-8")
        old = {stamp(x) for x in exam_items(Path(d))}
    out = [x for x in exam_items() if stamp(x) not in old and x["id"].startswith(tuple(sys.argv[2:] or [""]))]
    save(RESULTS / "panel-changed.json", out)
    print(len(out), "items to sit:", " ".join(x["id"] for x in out))


if __name__ == "__main__":
    main()

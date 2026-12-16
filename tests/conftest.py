import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def election():
    """The worked example from the prompt, in the stored shape."""
    from stet.desk import Brief, assemble

    d = json.loads((ROOT / "src/stet/prompts/example_maths.json").read_text(encoding="utf-8"))
    return assemble(Brief("ex-1", "percentages", "shares of one base", 2), d)


@pytest.fixture
def row_puzzle():
    """Six people, six seats, two arrangements."""
    return {
        "vars": {c: "1..6" for c in "PQRSTU"},
        "different": [list("PQRSTU")],
        "derive": [["gap", "abs(P - Q)"]],
        "rules": [{"text": "", "expr": e} for e in ("gap == 2", "R == 1 or R == 6", "S < T", "abs(T - U) == 1", "Q == 4")],
    }

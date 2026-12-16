"""Talking to a model, and keeping a tape of it.

The rest of the code asks for one thing: send this prompt, get back JSON in this shape. Which company answers is a setting.
Every answer is written to a tape, keyed by the exact prompt, so a run can be played back later with no key and no network, and
gives the same questions.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol


class ModelError(RuntimeError):
    """The model did not give a usable answer."""


@dataclass
class Reply:
    data: dict[str, Any]
    model: str
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0
    seconds: float = 0.0
    from_tape: bool = False
    key: str = ""


class Model(Protocol):
    name: str

    def ask(self, prompt: str, schema: dict[str, Any], system: str = "") -> Reply: ...


def tape_key(model: str, system: str, prompt: str, schema: dict[str, Any]) -> str:
    blob = json.dumps([model, system, prompt, schema], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()[:24]


@dataclass
class Tape:
    """A model that remembers. With live=None it only plays back."""

    path: Path
    live: Model | None = None
    name: str = ""
    _seen: dict[str, dict[str, Any]] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def __post_init__(self) -> None:
        self.path = Path(self.path)
        self.name = self.name or (self.live.name if self.live else "tape")
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    row = json.loads(line)
                    self._seen[row["key"]] = row

    def ask(self, prompt: str, schema: dict[str, Any], system: str = "") -> Reply:
        key = tape_key(self.name, system, prompt, schema)
        row = self._seen.get(key)
        if row:
            return Reply(row["data"], row["model"], row["in"], row["out"], row["usd"], row["s"], from_tape=True, key=key)
        if self.live is None:
            raise ModelError("This prompt is not on the tape, and there is no live model to ask.")
        r = self.live.ask(prompt, schema, system)
        row = {"key": key, "model": r.model, "in": r.tokens_in, "out": r.tokens_out, "usd": round(r.cost_usd, 6), "s": round(r.seconds, 2), "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "data": r.data}
        r.key = key
        with self._lock:
            self._seen[key] = row
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return r


def connect(spec: str, **kw: Any) -> Model:
    """'anthropic:claude-sonnet-5-5', 'openai:gpt-...', 'gemini:...', 'ollama:qwen3:8b' or 'claude-cli:sonnet'."""
    from stet.llm import providers

    kind, _, model = spec.partition(":")
    if kind not in providers.KINDS:
        raise ModelError(f"unknown provider '{kind}'. Use one of {', '.join(providers.KINDS)}")
    return providers.KINDS[kind](model, **kw)


def plain(v: Any) -> Any:
    """Long dashes become hyphens. They are the house style of models, not of exam papers."""
    if isinstance(v, str):
        return v.replace(" — ", ", ").replace("—", "-").replace("–", "-").replace("’", "'").replace("‘", "'")
    if isinstance(v, list):
        return [plain(x) for x in v]
    if isinstance(v, dict):
        return {k: plain(x) for k, x in v.items()}
    return v

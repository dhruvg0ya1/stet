"""One small class per provider. Each takes a prompt and a JSON schema and gives back a Reply."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from typing import Any

from stet.llm import ModelError, Reply


def _parse(text: str) -> dict[str, Any]:
    t = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", text.strip())
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", t, re.S)
        if m:
            return json.loads(m[0])
        raise


def _post(url: str, headers: dict[str, str], body: dict[str, Any], timeout: float = 300, tries: int = 4) -> dict[str, Any]:
    import httpx

    for n in range(tries):
        try:
            r = httpx.post(url, headers=headers, json=body, timeout=timeout)
            if r.status_code in (429, 500, 502, 503, 529) and n < tries - 1:
                time.sleep(float(r.headers.get("retry-after") or 2**n))
                continue
            if r.status_code >= 400:
                raise ModelError(f"{r.status_code}: {r.text[:300]}")
            return r.json()
        except httpx.TransportError as e:
            if n == tries - 1:
                raise ModelError(str(e)) from e
            time.sleep(2**n)
    raise ModelError("no answer")


class Anthropic:
    def __init__(self, model: str, key: str | None = None, max_tokens: int = 16000):
        self.name, self.key, self.max_tokens = model, key or os.environ.get("ANTHROPIC_API_KEY", ""), max_tokens

    def ask(self, prompt: str, schema: dict[str, Any], system: str = "") -> Reply:
        start = time.time()
        body = {
            "model": self.name, "max_tokens": self.max_tokens, "system": system or "Answer with the tool.",
            "messages": [{"role": "user", "content": prompt}],
            "tools": [{"name": "answer", "description": "Give the answer in this shape.", "input_schema": schema}],
            "tool_choice": {"type": "tool", "name": "answer"},
        }  # fmt: skip
        d = _post("https://api.anthropic.com/v1/messages", {"x-api-key": self.key, "anthropic-version": "2023-06-01"}, body)
        data = next((b["input"] for b in d["content"] if b["type"] == "tool_use"), None)
        if data is None:
            raise ModelError("no structured answer")
        return Reply(data, self.name, d["usage"]["input_tokens"], d["usage"]["output_tokens"], 0.0, time.time() - start)


class OpenAI:
    """OpenAI and everything that speaks its dialect: Groq, Together, vLLM, LM Studio."""

    def __init__(self, model: str, key: str | None = None, base: str | None = None):
        self.name = model
        self.key = key or os.environ.get("OPENAI_API_KEY", "")
        self.base = (base or os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")

    def ask(self, prompt: str, schema: dict[str, Any], system: str = "") -> Reply:
        start = time.time()
        body = {
            "model": self.name,
            "messages": [{"role": "system", "content": system or "Answer in JSON."}, {"role": "user", "content": prompt}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "answer", "schema": schema}},
        }
        d = _post(f"{self.base}/chat/completions", {"authorization": f"Bearer {self.key}"}, body)
        u = d.get("usage") or {}
        return Reply(_parse(d["choices"][0]["message"]["content"]), self.name, u.get("prompt_tokens", 0), u.get("completion_tokens", 0), 0.0, time.time() - start)


class Ollama(OpenAI):
    def __init__(self, model: str, base: str | None = None):
        super().__init__(model, "ollama", base or os.environ.get("OLLAMA_BASE_URL") or "http://localhost:11434/v1")


class Gemini:
    def __init__(self, model: str, key: str | None = None):
        self.name, self.key = model, key or os.environ.get("GOOGLE_API_KEY", "")

    def ask(self, prompt: str, schema: dict[str, Any], system: str = "") -> Reply:
        start = time.time()
        body: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": schema},
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        d = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{self.name}:generateContent", {"x-goog-api-key": self.key}, body)
        try:
            text = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"] if not p.get("thought"))
        except (KeyError, IndexError) as e:
            raise ModelError(f"no text in the answer: {str(d)[:200]}") from e
        u = d.get("usageMetadata") or {}
        return Reply(_parse(text), self.name, u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0), 0.0, time.time() - start)


class ClaudeCLI:
    """The Claude command line, signed in on this machine. Handy while developing: no key to manage, and it reports the cost."""

    def __init__(self, model: str, effort: str = "medium", timeout: int = 900):
        self.model, self.effort, self.timeout = model, effort, timeout
        self.name = model if effort == "medium" else f"{model}@{effort}"
        self.bin = os.environ.get("CLAUDE_BIN") or shutil.which("claude") or "claude"

    def ask(self, prompt: str, schema: dict[str, Any], system: str = "") -> Reply:
        start = time.time()
        cmd = [
            self.bin, "-p", prompt, "--model", self.model, "--effort", self.effort, "--tools", "", "--strict-mcp-config",
            "--setting-sources", "", "--no-session-persistence", "--output-format", "json", "--json-schema", json.dumps(schema),
            "--system-prompt", system or "Answer in the given JSON shape.",
        ]  # fmt: skip
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout, cwd="/tmp", stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired as e:
            raise ModelError("timed out") from e
        try:
            out = json.loads(r.stdout)
        except json.JSONDecodeError as e:
            raise ModelError((r.stderr or r.stdout)[-300:] or "no output") from e
        if out.get("is_error"):
            raise ModelError(str(out.get("result"))[:300])
        data = out.get("structured_output") or out.get("result")
        if isinstance(data, str):
            data = _parse(data)
        u = out.get("usage") or {}
        tokens_in = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
        return Reply(data, self.name, tokens_in, u.get("output_tokens", 0), out.get("total_cost_usd") or 0.0, time.time() - start)


KINDS: dict[str, Any] = {"anthropic": Anthropic, "openai": OpenAI, "gemini": Gemini, "ollama": Ollama, "claude-cli": ClaudeCLI}

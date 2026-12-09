"""Model access through any OpenAI-compatible endpoint (OpenAI, Ollama, vLLM, LM Studio).

Standard library only (urllib), so there is nothing extra to install.

Record and replay: every live call is saved to recordings/<model>.json. In "replay" mode
answers come only from that file, so the demo still works if Wi-Fi or the API fails.
Replayed answers are real outputs captured during your rehearsal, never invented.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path


@dataclass
class LLMResult:
    text: str
    input_tokens: int
    output_tokens: int
    source: str          # "live", "replay" or "stub"
    tokens_estimated: bool = False


def estimate_tokens(text: str) -> int:
    """Rough rule of thumb for English: about 4 characters per token. Labelled 'est.' wherever shown."""
    return max(1, round(len(text) / 4))


class OpenAICompatibleChat:
    def __init__(self, model: str, base_url: str, api_key: str = "", temperature: float = 0.0,
                 max_tokens: int = 400, timeout_s: float = 60.0):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout_s = timeout_s

    def __call__(self, messages: list[dict]) -> LLMResult:
        body = json.dumps({
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key or 'none'}"},
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(f"Model call failed: HTTP {e.code} from {self.base_url}: {detail}") from e
        except urllib.error.URLError as e:
            raise RuntimeError(f"Cannot reach {self.base_url} ({e.reason}). Is the server running, or use --llm replay") from e
        text = data["choices"][0]["message"].get("content") or ""
        usage = data.get("usage") or {}
        prompt_text = " ".join(m["content"] for m in messages)
        it, ot = usage.get("prompt_tokens"), usage.get("completion_tokens")
        return LLMResult(text, it or estimate_tokens(prompt_text), ot or estimate_tokens(text),
                         "live", tokens_estimated=not (it and ot))


class RecordingLLM:
    """Wraps a live model. mode: 'live' (always call, record), 'auto' (replay if recorded, else call),
    'replay' (recordings only, never call)."""

    def __init__(self, inner, model_name: str, mode: str, recordings_dir: str | Path):
        self.inner, self.model, self.mode = inner, model_name, mode
        safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in model_name)
        self.path = Path(recordings_dir) / f"{safe}.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.cache = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}

    def key(self, messages: list[dict]) -> str:
        return hashlib.sha256((self.model + json.dumps(messages, sort_keys=True)).encode()).hexdigest()

    def __call__(self, messages: list[dict]) -> LLMResult:
        k = self.key(messages)
        if self.mode in ("replay", "auto") and k in self.cache:
            r = self.cache[k]
            return LLMResult(r["text"], r["input_tokens"], r["output_tokens"], "replay", r.get("est", False))
        if self.mode == "replay":
            raise RuntimeError("No recording for this exact question, user and mode. Rehearse it once with "
                               "--llm live (or run `uv run northwind rehearse`) to record it.")
        res = self.inner(messages)
        self.cache[k] = {"text": res.text, "input_tokens": res.input_tokens, "output_tokens": res.output_tokens,
                         "est": res.tokens_estimated, "recorded_at": time.strftime("%Y-%m-%d %H:%M")}
        self.path.write_text(json.dumps(self.cache, indent=2), encoding="utf-8")
        return res


class StubLLM:
    """For tests: returns canned answers, never touches the network."""

    def __init__(self, answer: str = "stub answer"):
        self.answer = answer
        self.calls: list[list[dict]] = []

    def __call__(self, messages: list[dict]) -> LLMResult:
        self.calls.append(messages)
        text = self.answer(messages) if callable(self.answer) else self.answer
        prompt_text = " ".join(m["content"] for m in messages)
        return LLMResult(text, estimate_tokens(prompt_text), estimate_tokens(text), "stub", True)


def build_llm(cfg: dict, mode: str, root: str | Path = "."):
    """mode: live | auto | replay | none. Returns None for 'none' (retrieval only)."""
    if mode == "none":
        return None
    p = cfg["provider"]
    api_key = os.environ.get(p.get("api_key_env", ""), "") if p.get("api_key_env") else p.get("api_key", "")
    inner = OpenAICompatibleChat(p["model"], p["base_url"], api_key, p.get("temperature", 0.0),
                                 p.get("max_tokens", 400), p.get("timeout_s", 60))
    return RecordingLLM(inner, p["model"], mode, Path(root) / cfg.get("recordings_dir", "recordings"))

"""LLM access.  One tiny interface, three back-ends, chosen in config/config.json (see config/config.sample.json).

  openai_compat : any server that speaks POST {base_url}/chat/completions  (Ollama, Groq, OpenRouter, Gemini's OpenAI-compatible
                  endpoint, OpenAI ...)
  anthropic     : Anthropic Messages API
  stub          : offline test double - returns a fixed marker text, NEVER used for evaluation results
API keys are read from environment variables (the config only names the variable); nothing secret is stored in the repository.
"""
import json
import os
import time
from dataclasses import dataclass

import requests

from kgqa.paths import ROOT


@dataclass
class LLMResult:
    text: str
    provider: str
    model: str
    seconds: float
    usage: dict


class LLMError(RuntimeError):
    pass


def load_config(path=None):
    path = path or os.environ.get("KGQA_CONFIG") or (ROOT / "config" / "config.json")
    path = os.fspath(path)
    if not os.path.exists(path):
        raise LLMError(f"No config at {path}. Copy config/config.sample.json to config/config.json and edit it.")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


class LLMClient:
    provider = "base"

    def __init__(self, cfg):
        self.cfg = cfg
        self.model = cfg["model"]
        self.temperature = cfg.get("temperature", 0.0)
        self.max_tokens = cfg.get("max_tokens", 700)
        self.timeout = cfg.get("timeout_seconds", 120)

    def complete(self, system: str, user: str) -> LLMResult:
        raise NotImplementedError

    def _post(self, url, headers, payload):
        last = None
        for attempt in range(4):
            try:
                r = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
                if r.status_code in (429, 500, 502, 503, 529):
                    last = f"HTTP {r.status_code}: {r.text[:200]}"
                    time.sleep(2 ** attempt * 2)
                    continue
                if r.status_code >= 400:
                    raise LLMError(f"HTTP {r.status_code}: {r.text[:300]}")
                return r.json()
            except requests.RequestException as e:
                last = str(e)
                time.sleep(2 ** attempt)
        raise LLMError(f"LLM request failed after retries: {last}")


class OpenAICompatClient(LLMClient):
    provider = "openai_compat"

    def complete(self, system, user):
        key_env = self.cfg.get("api_key_env")
        key = os.environ.get(key_env, "") if key_env else ""
        if key_env and not key:
            raise LLMError(f"Environment variable {key_env} is not set (it must hold your API key).")
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        payload = {"model": self.model, "temperature": self.temperature, "max_tokens": self.max_tokens,
                   "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        t = time.time()
        data = self._post(self.cfg["base_url"].rstrip("/") + "/chat/completions", headers, payload)
        try:
            text = data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError) as e:
            raise LLMError(f"Unexpected response: {str(data)[:300]}") from e
        return LLMResult(text.strip(), self.provider, self.model, time.time() - t, data.get("usage", {}))


class AnthropicClient(LLMClient):
    provider = "anthropic"

    def complete(self, system, user):
        key = os.environ.get(self.cfg.get("api_key_env", "ANTHROPIC_API_KEY"), "")
        if not key:
            raise LLMError("Environment variable ANTHROPIC_API_KEY (or the one named in config) is not set.")
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
        payload = {"model": self.model, "max_tokens": self.max_tokens, "temperature": self.temperature, "system": system,
                   "messages": [{"role": "user", "content": user}]}
        t = time.time()
        data = self._post("https://api.anthropic.com/v1/messages", headers, payload)
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        return LLMResult(text.strip(), self.provider, self.model, time.time() - t, data.get("usage", {}))


class StubClient(LLMClient):
    """Offline test double.  Output starts with [STUB-LLM] so it can never be mistaken for a real model answer."""
    provider = "stub"

    def complete(self, system, user):
        return LLMResult("[STUB-LLM] no real model was called.", "stub", "stub", 0.0, {})


def get_client(cfg=None):
    cfg = cfg or load_config()
    kind = cfg.get("provider", "openai_compat")
    cls = {"openai_compat": OpenAICompatClient, "anthropic": AnthropicClient, "stub": StubClient}.get(kind)
    if cls is None:
        raise LLMError(f"Unknown provider '{kind}' (use openai_compat, anthropic or stub)")
    return cls(cfg)

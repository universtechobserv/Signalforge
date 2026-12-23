"""Minimal Ollama client: list chat models, stream a chat reply. Stdlib only."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Iterator

OLLAMA = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
PREFERRED_MODELS = ("qwen3.5:9b", "qwen3.5:4b")


def models(base: str = OLLAMA) -> dict:
    try:
        with urllib.request.urlopen(f"{base}/api/tags", timeout=3) as r:
            tags = json.loads(r.read())["models"]
    except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
        return {"ok": False, "error": f"Ollama not reachable at {base}: {e}", "models": []}
    chat = [m["name"] for m in tags if "completion" in (m.get("capabilities") or ["completion"])
            and "embed" not in m["name"] and "bge" not in m["name"]]
    default = os.getenv("SIGNALFORGE_OLLAMA_MODEL") or next((m for m in PREFERRED_MODELS if m in chat),
                                                            chat[0] if chat else None)
    return {"ok": bool(chat), "models": chat, "default": default,
            "error": "" if chat else "Ollama has no chat models; run: ollama pull qwen3.5:4b"}


def chat_json(model: str, messages: list[dict], base: str = OLLAMA) -> str:
    """One non-streamed reply, constrained to JSON. Returns the raw text; the caller validates it."""
    body = {"model": model, "messages": messages, "stream": False, "think": False, "keep_alive": "30m",
            "format": "json", "options": {"temperature": 0.2}}
    req = urllib.request.Request(f"{base}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        data = json.loads(r.read())
    if data.get("error"):
        raise RuntimeError(data["error"])
    return (data.get("message") or {}).get("content", "")


def chat_stream(model: str, messages: list[dict], base: str = OLLAMA) -> Iterator[str]:
    body = {"model": model, "messages": messages, "stream": True, "think": False, "keep_alive": "30m",
            "options": {"temperature": 0.3}}
    req = urllib.request.Request(f"{base}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        for line in r:
            if not line.strip():
                continue
            chunk = json.loads(line)
            if chunk.get("error"):
                raise RuntimeError(chunk["error"])
            text = (chunk.get("message") or {}).get("content", "")
            if text:
                yield text
            if chunk.get("done"):
                return

"""Minimal HTTP client for a local Ollama server.

Only two endpoints are used:
- ``POST /api/embed`` for embeddings
- ``POST /api/chat`` for generation
"""

from __future__ import annotations

import re
from typing import Any

import httpx
import numpy as np

_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)


class OllamaError(RuntimeError):
    pass


class OllamaClient:
    def __init__(self, host: str = "http://localhost:11434", timeout: float = 120.0):
        self.host = host.rstrip("/")
        self._http = httpx.Client(base_url=self.host, timeout=timeout)

    def close(self) -> None:
        self._http.close()

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            resp = self._http.post(path, json=payload)
        except httpx.HTTPError as exc:
            raise OllamaError(f"Cannot reach Ollama at {self.host}: {exc}") from exc
        if resp.status_code != 200:
            raise OllamaError(f"Ollama {path} returned {resp.status_code}: {resp.text}")
        return resp.json()

    def list_models(self) -> list[str]:
        try:
            resp = self._http.get("/api/tags")
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise OllamaError(f"Cannot reach Ollama at {self.host}: {exc}") from exc
        return [m["name"] for m in resp.json().get("models", [])]

    def embed(self, model: str, texts: list[str], batch_size: int = 32) -> np.ndarray:
        """Return L2-normalised embeddings with shape (len(texts), dim)."""
        vectors: list[list[float]] = []
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            data = self._post("/api/embed", {"model": model, "input": batch})
            vectors.extend(data["embeddings"])
        if not vectors:
            return np.zeros((0, 0), dtype=np.float32)
        arr = np.asarray(vectors, dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return arr / norms

    def chat(
        self,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 512,
    ) -> str:
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            # qwen3 is a reasoning model; turn thinking off so the answer
            # comes back directly and quickly.
            "think": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        data = self._post("/api/chat", payload)
        content = data.get("message", {}).get("content", "")
        return _THINK_BLOCK.sub("", content).strip()

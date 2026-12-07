"""Runtime settings, read from environment variables with defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env(name: str, default: str) -> str:
    return os.getenv(name) or default


@dataclass(frozen=True)
class Settings:
    ollama_host: str = field(
        default_factory=lambda: _env("OLLAMA_HOST_URL", "http://localhost:11434")
    )
    embedding_model: str = field(
        default_factory=lambda: _env("BENTOSERVE_EMBEDDING_MODEL", "embeddinggemma")
    )
    llm_model: str = field(
        default_factory=lambda: _env("BENTOSERVE_LLM_MODEL", "qwen3:1.7b")
    )
    index_dir: Path = field(
        default_factory=lambda: Path(_env("BENTOSERVE_INDEX_DIR", "index"))
    )
    chunk_size: int = field(
        default_factory=lambda: int(_env("BENTOSERVE_CHUNK_SIZE", "120"))
    )
    chunk_overlap: int = field(
        default_factory=lambda: int(_env("BENTOSERVE_CHUNK_OVERLAP", "30"))
    )
    top_k: int = field(default_factory=lambda: int(_env("BENTOSERVE_TOP_K", "4")))
    min_score: float = field(
        default_factory=lambda: float(_env("BENTOSERVE_MIN_SCORE", "0.3"))
    )
    temperature: float = field(
        default_factory=lambda: float(_env("BENTOSERVE_TEMPERATURE", "0.2"))
    )
    max_tokens: int = field(
        default_factory=lambda: int(_env("BENTOSERVE_MAX_TOKENS", "512"))
    )
    timeout: float = field(
        default_factory=lambda: float(_env("BENTOSERVE_OLLAMA_TIMEOUT", "120"))
    )


def get_settings() -> Settings:
    return Settings()

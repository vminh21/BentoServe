"""ContextRegistry: an in-memory vector store for chunks, persisted to disk.

Layout on disk (``index_dir``)::

    embeddings.npy   float32 matrix, one L2-normalised row per chunk
    chunks.jsonl     one chunk record per line, same order as the matrix
    meta.json        embedding model name, dimension, chunk count

Search is a brute-force cosine similarity (a dot product, since rows are
normalised). That is fast enough for tens of thousands of chunks.
"""

from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from ..data.chunker import Chunk

DEFAULT_NAMESPACE = "default"


@dataclass
class SearchResult:
    chunk: Chunk
    score: float
    namespace: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.chunk.id,
            "text": self.chunk.text,
            "source": self.chunk.source,
            "score": round(self.score, 4),
            "namespace": self.namespace,
        }


class ContextRegistry:
    def __init__(self, embedding_model: str | None = None):
        self.embedding_model = embedding_model
        self._chunks: list[Chunk] = []
        self._namespaces: list[str] = []
        self._index: dict[str, int] = {}
        self._matrix: np.ndarray | None = None
        self._lock = threading.RLock()

    def __len__(self) -> int:
        return len(self._chunks)

    @property
    def dim(self) -> int | None:
        return None if self._matrix is None else int(self._matrix.shape[1])

    def namespaces(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for ns in self._namespaces:
            counts[ns] = counts.get(ns, 0) + 1
        return counts

    def add(
        self,
        chunks: Sequence[Chunk],
        embeddings: np.ndarray,
        namespace: str = DEFAULT_NAMESPACE,
    ) -> int:
        """Add chunks with their embeddings. Existing chunk ids are replaced.

        Returns the number of new chunks (replacements are not counted).
        """
        embeddings = np.asarray(embeddings, dtype=np.float32)
        if len(chunks) == 0:
            return 0
        if embeddings.ndim != 2 or embeddings.shape[0] != len(chunks):
            raise ValueError(
                f"Expected embeddings of shape ({len(chunks)}, dim), got {embeddings.shape}"
            )
        embeddings = _normalize_rows(embeddings)

        with self._lock:
            if self._matrix is not None and embeddings.shape[1] != self._matrix.shape[1]:
                raise ValueError(
                    f"Embedding dim {embeddings.shape[1]} does not match registry dim "
                    f"{self._matrix.shape[1]}"
                )
            old_count = len(self._chunks)
            new_rows: list[np.ndarray] = []
            added = 0
            for chunk, vector in zip(chunks, embeddings):
                row = self._index.get(chunk.id)
                if row is None:
                    self._index[chunk.id] = len(self._chunks)
                    self._chunks.append(chunk)
                    self._namespaces.append(namespace)
                    new_rows.append(vector)
                    added += 1
                    continue
                # Replace an existing chunk (from before this call or earlier
                # in this same batch).
                self._chunks[row] = chunk
                self._namespaces[row] = namespace
                if row < old_count:
                    assert self._matrix is not None
                    self._matrix[row] = vector
                else:
                    new_rows[row - old_count] = vector
            if new_rows:
                stacked = np.vstack(new_rows)
                self._matrix = (
                    stacked if self._matrix is None else np.vstack([self._matrix, stacked])
                )
            return added

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 4,
        namespace: str | None = None,
        min_score: float | None = None,
    ) -> list[SearchResult]:
        with self._lock:
            if self._matrix is None or not self._chunks:
                return []
            query = np.asarray(query_embedding, dtype=np.float32).reshape(-1)
            if query.shape[0] != self._matrix.shape[1]:
                raise ValueError(
                    f"Query dim {query.shape[0]} does not match registry dim "
                    f"{self._matrix.shape[1]}"
                )
            norm = np.linalg.norm(query)
            if norm == 0:
                return []
            scores = self._matrix @ (query / norm)
            if namespace is not None:
                mask = np.array([ns == namespace for ns in self._namespaces])
                scores = np.where(mask, scores, -np.inf)
            order = np.argsort(-scores)[: max(top_k, 0)]
            results: list[SearchResult] = []
            for row in order:
                score = float(scores[row])
                if not np.isfinite(score):
                    continue
                if min_score is not None and score < min_score:
                    continue
                results.append(SearchResult(self._chunks[row], score, self._namespaces[row]))
            return results

    def clear(self, namespace: str | None = None) -> int:
        with self._lock:
            if namespace is None:
                removed = len(self._chunks)
                self._chunks, self._namespaces, self._index = [], [], {}
                self._matrix = None
                return removed
            keep = [i for i, ns in enumerate(self._namespaces) if ns != namespace]
            return self._keep_rows(keep)

    def sources(self) -> list[dict[str, Any]]:
        """One entry per (source, namespace) with its chunk count."""
        with self._lock:
            grouped: dict[tuple[str, str], dict[str, Any]] = {}
            for chunk, ns in zip(self._chunks, self._namespaces):
                key = (chunk.source, ns)
                entry = grouped.get(key)
                if entry is None:
                    entry = grouped[key] = {
                        "source": chunk.source,
                        "namespace": ns,
                        "chunks": 0,
                        "words": 0,
                        "title": chunk.metadata.get("title") or chunk.source,
                        "preview": chunk.text[:160],
                    }
                entry["chunks"] += 1
                entry["words"] += len(chunk.text.split())
            return sorted(grouped.values(), key=lambda e: (e["namespace"], e["source"]))

    def remove_source(self, source: str, namespace: str | None = None) -> int:
        """Delete every chunk of a source (optionally only in one namespace)."""
        with self._lock:
            keep = [
                i
                for i, (c, ns) in enumerate(zip(self._chunks, self._namespaces))
                if not (c.source == source and (namespace is None or ns == namespace))
            ]
            return self._keep_rows(keep)

    def _keep_rows(self, keep: list[int]) -> int:
        removed = len(self._chunks) - len(keep)
        if removed:
            self._chunks = [self._chunks[i] for i in keep]
            self._namespaces = [self._namespaces[i] for i in keep]
            self._matrix = self._matrix[keep] if self._matrix is not None and keep else None
            self._index = {c.id: i for i, c in enumerate(self._chunks)}
        return removed

    def save(self, index_dir: str | Path) -> None:
        index_dir = Path(index_dir)
        index_dir.mkdir(parents=True, exist_ok=True)
        with self._lock:
            matrix = (
                self._matrix if self._matrix is not None else np.zeros((0, 0), np.float32)
            )
            np.save(index_dir / "embeddings.npy", matrix)
            with (index_dir / "chunks.jsonl").open("w", encoding="utf-8") as f:
                for chunk, ns in zip(self._chunks, self._namespaces):
                    record = asdict(chunk)
                    record["namespace"] = ns
                    f.write(json.dumps(record, ensure_ascii=False) + "\n")
            meta = {
                "embedding_model": self.embedding_model,
                "dim": self.dim,
                "count": len(self._chunks),
                "namespaces": self.namespaces(),
            }
            (index_dir / "meta.json").write_text(
                json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
            )

    @classmethod
    def load(cls, index_dir: str | Path) -> "ContextRegistry":
        index_dir = Path(index_dir)
        meta = json.loads((index_dir / "meta.json").read_text(encoding="utf-8"))
        registry = cls(embedding_model=meta.get("embedding_model"))
        chunks: list[Chunk] = []
        namespaces: list[str] = []
        with (index_dir / "chunks.jsonl").open(encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                record = json.loads(line)
                namespaces.append(record.pop("namespace", DEFAULT_NAMESPACE))
                chunks.append(Chunk(**record))
        matrix = np.load(index_dir / "embeddings.npy")
        if chunks:
            if matrix.shape[0] != len(chunks):
                raise ValueError(
                    f"Corrupt index: {matrix.shape[0]} vectors for {len(chunks)} chunks"
                )
            registry._chunks = chunks
            registry._namespaces = namespaces
            registry._index = {c.id: i for i, c in enumerate(chunks)}
            registry._matrix = matrix.astype(np.float32)
        return registry

    @classmethod
    def load_or_create(
        cls, index_dir: str | Path, embedding_model: str | None = None
    ) -> "ContextRegistry":
        if (Path(index_dir) / "meta.json").exists():
            registry = cls.load(index_dir)
            if (
                embedding_model
                and registry.embedding_model
                and registry.embedding_model != embedding_model
            ):
                raise ValueError(
                    f"Index at {index_dir} was built with {registry.embedding_model!r}, "
                    f"but the service is configured for {embedding_model!r}. "
                    "Re-run scripts/ingest.py or change BENTOSERVE_EMBEDDING_MODEL."
                )
            return registry
        return cls(embedding_model=embedding_model)


def _normalize_rows(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms

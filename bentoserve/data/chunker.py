"""Split documents into overlapping word windows.

Chunks are sized in words rather than model tokens, so the data pipeline
does not depend on any tokenizer. Keep chunk_size well below the embedding
model's context window (embeddinggemma accepts 2048 tokens).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

from .loader import Document


@dataclass
class Chunk:
    id: str
    doc_id: str
    text: str
    source: str
    position: int
    metadata: dict[str, Any] = field(default_factory=dict)


def split_words(text: str, chunk_size: int, overlap: int) -> list[str]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if not 0 <= overlap < chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size")

    words = text.split()
    if not words:
        return []
    step = chunk_size - overlap
    windows: list[str] = []
    for start in range(0, len(words), step):
        window = words[start : start + chunk_size]
        windows.append(" ".join(window))
        if start + chunk_size >= len(words):
            break
    return windows


def chunk_document(doc: Document, chunk_size: int = 120, overlap: int = 30) -> list[Chunk]:
    chunks: list[Chunk] = []
    for position, piece in enumerate(split_words(doc.text, chunk_size, overlap)):
        chunks.append(
            Chunk(
                id=f"{doc.id}:{position}",
                doc_id=doc.id,
                text=piece,
                source=doc.source,
                position=position,
                metadata=dict(doc.metadata),
            )
        )
    return chunks


def chunk_documents(
    docs: Iterable[Document], chunk_size: int = 120, overlap: int = 30
) -> list[Chunk]:
    out: list[Chunk] = []
    for doc in docs:
        out.extend(chunk_document(doc, chunk_size, overlap))
    return out

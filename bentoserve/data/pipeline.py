"""Data processing pipeline: load -> clean -> chunk."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Iterable

from .chunker import Chunk, chunk_documents
from .cleaner import clean_text
from .loader import Document, load_directory


def process_documents(
    docs: Iterable[Document], chunk_size: int = 120, overlap: int = 30
) -> list[Chunk]:
    cleaned: list[Document] = []
    for doc in docs:
        text = clean_text(doc.text)
        if text:
            cleaned.append(replace(doc, text=text))
    return chunk_documents(cleaned, chunk_size, overlap)


def process_directory(
    directory: str | Path, chunk_size: int = 120, overlap: int = 30
) -> list[Chunk]:
    return process_documents(load_directory(directory), chunk_size, overlap)

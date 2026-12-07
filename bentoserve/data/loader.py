"""Load raw documents from disk.

Supported formats:
- ``.txt`` and ``.md``: one file is one document.
- ``.jsonl``: one JSON object per line with a ``text`` field and optional
  ``id``, ``source`` and ``metadata`` fields.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

SUPPORTED_SUFFIXES = {".txt", ".md", ".jsonl"}


@dataclass
class Document:
    id: str
    text: str
    source: str
    metadata: dict[str, Any] = field(default_factory=dict)


def make_doc_id(source: str, text: str) -> str:
    digest = hashlib.sha1(f"{source}\n{text}".encode("utf-8")).hexdigest()
    return digest[:16]


def load_file(path: str | Path) -> list[Document]:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError(f"Unsupported file type: {path}")

    if suffix == ".jsonl":
        return list(_load_jsonl(path))

    text = path.read_text(encoding="utf-8")
    source = path.as_posix()
    return [
        Document(
            id=make_doc_id(source, text),
            text=text,
            source=source,
            metadata={"format": suffix.lstrip("."), "title": path.stem},
        )
    ]


def _load_jsonl(path: Path) -> Iterable[Document]:
    with path.open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            if "text" not in record:
                raise ValueError(f"{path}:{lineno} is missing the 'text' field")
            text = str(record["text"])
            source = str(record.get("source") or f"{path.as_posix()}#{lineno}")
            yield Document(
                id=str(record.get("id") or make_doc_id(source, text)),
                text=text,
                source=source,
                metadata=dict(record.get("metadata") or {}),
            )


def load_directory(directory: str | Path, recursive: bool = True) -> list[Document]:
    directory = Path(directory)
    if not directory.is_dir():
        raise NotADirectoryError(directory)
    pattern = "**/*" if recursive else "*"
    files = sorted(
        p for p in directory.glob(pattern)
        if p.is_file() and p.suffix.lower() in SUPPORTED_SUFFIXES
    )
    documents: list[Document] = []
    for file in files:
        documents.extend(load_file(file))
    return documents

"""RAGPipeline: glue between data processing, retrieval, templates and the LLM.

The embedding and generation functions are injected, so the pipeline can be
tested with fakes and reused outside BentoML.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator, Sequence

import numpy as np

from .context.registry import DEFAULT_NAMESPACE, ContextRegistry, SearchResult
from .data.loader import Document, make_doc_id
from .data.pipeline import process_documents
from .templates.question_templates import TemplateRegistry

EmbedFn = Callable[[list[str]], np.ndarray]
GenerateFn = Callable[[list[dict[str, str]]], str]
StreamFn = Callable[[list[dict[str, str]]], Iterator[str]]

NO_CONTEXT_ANSWER = "Không tìm thấy thông tin liên quan trong tài liệu đã nạp."


def _ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 1)


@dataclass
class Prepared:
    """Everything decided before the LLM is called."""

    question: str
    template: str
    contexts: list[SearchResult]
    messages: list[dict[str, str]]
    timings: dict[str, float]


@dataclass
class Answer:
    question: str
    answer: str
    template: str
    contexts: list[SearchResult] = field(default_factory=list)
    messages: list[dict[str, str]] = field(default_factory=list)
    timings: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "question": self.question,
            "answer": self.answer,
            "template": self.template,
            "contexts": [c.to_dict() for c in self.contexts],
            "messages": self.messages,
            "timings": self.timings,
        }


class RAGPipeline:
    def __init__(
        self,
        registry: ContextRegistry,
        templates: TemplateRegistry,
        embed_fn: EmbedFn,
        generate_fn: GenerateFn,
        stream_fn: StreamFn | None = None,
        chunk_size: int = 120,
        chunk_overlap: int = 30,
        top_k: int = 4,
        min_score: float | None = None,
    ):
        self.registry = registry
        self.templates = templates
        self.embed_fn = embed_fn
        self.generate_fn = generate_fn
        self.stream_fn = stream_fn
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.top_k = top_k
        self.min_score = min_score

    def ingest(
        self, documents: Sequence[Document], namespace: str = DEFAULT_NAMESPACE
    ) -> dict[str, int]:
        chunks = process_documents(documents, self.chunk_size, self.chunk_overlap)
        if not chunks:
            return {"documents": len(documents), "chunks": 0, "added": 0}
        embeddings = self.embed_fn([c.text for c in chunks])
        added = self.registry.add(chunks, embeddings, namespace=namespace)
        return {"documents": len(documents), "chunks": len(chunks), "added": added}

    def ingest_texts(
        self, items: Sequence[dict[str, Any]], namespace: str = DEFAULT_NAMESPACE
    ) -> dict[str, int]:
        docs = []
        for i, item in enumerate(items):
            text = str(item["text"])
            source = str(item.get("source") or f"api:{i}")
            docs.append(
                Document(
                    id=str(item.get("id") or make_doc_id(source, text)),
                    text=text,
                    source=source,
                    metadata=dict(item.get("metadata") or {}),
                )
            )
        return self.ingest(docs, namespace=namespace)

    def retrieve(
        self,
        question: str,
        top_k: int | None = None,
        namespace: str | None = None,
    ) -> list[SearchResult]:
        query = self.embed_fn([question])[0]
        return self.registry.search(
            query,
            top_k=top_k or self.top_k,
            namespace=namespace,
            min_score=self.min_score,
        )

    def prepare(
        self,
        question: str,
        template: str | None = None,
        top_k: int | None = None,
        namespace: str | None = None,
    ) -> Prepared:
        question = question.strip()
        if not question:
            raise ValueError("question must not be empty")
        timings: dict[str, float] = {}

        t = time.perf_counter()
        chosen = self.templates.resolve(question, template)
        timings["template_ms"] = _ms(t)

        t = time.perf_counter()
        query = self.embed_fn([question])[0]
        timings["embed_ms"] = _ms(t)

        t = time.perf_counter()
        contexts = self.registry.search(
            query, top_k=top_k or self.top_k, namespace=namespace, min_score=self.min_score
        )
        timings["search_ms"] = _ms(t)

        messages = chosen.render(question, [c.chunk.text for c in contexts]) if contexts else []
        return Prepared(question, chosen.name, contexts, messages, timings)

    def ask(
        self,
        question: str,
        template: str | None = None,
        top_k: int | None = None,
        namespace: str | None = None,
    ) -> Answer:
        p = self.prepare(question, template, top_k, namespace)
        if not p.contexts:
            return Answer(p.question, NO_CONTEXT_ANSWER, p.template, [], [], p.timings)
        t = time.perf_counter()
        answer = self.generate_fn(p.messages)
        p.timings["generate_ms"] = _ms(t)
        return Answer(p.question, answer, p.template, p.contexts, p.messages, p.timings)

    def ask_stream(
        self,
        question: str,
        template: str | None = None,
        top_k: int | None = None,
        namespace: str | None = None,
    ) -> Iterator[dict[str, Any]]:
        """Yield pipeline events: meta, then token pieces, then done."""
        p = self.prepare(question, template, top_k, namespace)
        yield {
            "type": "meta",
            "question": p.question,
            "template": p.template,
            "contexts": [c.to_dict() for c in p.contexts],
            "messages": p.messages,
            "timings": p.timings,
        }
        if not p.contexts:
            yield {"type": "token", "text": NO_CONTEXT_ANSWER}
            yield {"type": "done", "timings": p.timings, "no_context": True}
            return
        t = time.perf_counter()
        first_token_ms = None
        if self.stream_fn is not None:
            for piece in self.stream_fn(p.messages):
                if first_token_ms is None:
                    first_token_ms = _ms(t)
                yield {"type": "token", "text": piece}
        else:
            yield {"type": "token", "text": self.generate_fn(p.messages)}
        p.timings["first_token_ms"] = first_token_ms if first_token_ms is not None else _ms(t)
        p.timings["generate_ms"] = _ms(t)
        yield {"type": "done", "timings": p.timings, "no_context": False}

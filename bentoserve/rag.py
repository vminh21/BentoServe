"""RAGPipeline: glue between data processing, retrieval, templates and the LLM.

The embedding and generation functions are injected, so the pipeline can be
tested with fakes and reused outside BentoML.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

import numpy as np

from .context.registry import DEFAULT_NAMESPACE, ContextRegistry, SearchResult
from .data.loader import Document, make_doc_id
from .data.pipeline import process_documents
from .templates.question_templates import TemplateRegistry

EmbedFn = Callable[[list[str]], np.ndarray]
GenerateFn = Callable[[list[dict[str, str]]], str]

NO_CONTEXT_ANSWER = "Không tìm thấy thông tin liên quan trong tài liệu đã nạp."


@dataclass
class Answer:
    question: str
    answer: str
    template: str
    contexts: list[SearchResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "question": self.question,
            "answer": self.answer,
            "template": self.template,
            "contexts": [c.to_dict() for c in self.contexts],
        }


class RAGPipeline:
    def __init__(
        self,
        registry: ContextRegistry,
        templates: TemplateRegistry,
        embed_fn: EmbedFn,
        generate_fn: GenerateFn,
        chunk_size: int = 120,
        chunk_overlap: int = 30,
        top_k: int = 4,
        min_score: float | None = None,
    ):
        self.registry = registry
        self.templates = templates
        self.embed_fn = embed_fn
        self.generate_fn = generate_fn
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

    def ask(
        self,
        question: str,
        template: str | None = None,
        top_k: int | None = None,
        namespace: str | None = None,
    ) -> Answer:
        question = question.strip()
        if not question:
            raise ValueError("question must not be empty")
        chosen = self.templates.resolve(question, template)
        contexts = self.retrieve(question, top_k=top_k, namespace=namespace)
        if not contexts:
            return Answer(question, NO_CONTEXT_ANSWER, chosen.name, [])
        messages = chosen.render(question, [c.chunk.text for c in contexts])
        answer = self.generate_fn(messages)
        return Answer(question, answer, chosen.name, contexts)

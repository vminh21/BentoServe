"""BentoML entry point.

Run with:  bentoml serve service:RAGService
"""

from __future__ import annotations

import json
import logging
import threading
from typing import Generator, Optional

import bentoml
from bentoml.exceptions import InvalidArgument, ServiceUnavailable
from pydantic import BaseModel, Field

from bentoserve.config import get_settings
from bentoserve.context.registry import DEFAULT_NAMESPACE, ContextRegistry
from bentoserve.ollama_client import OllamaClient, OllamaError
from bentoserve.rag import RAGPipeline
from bentoserve.templates.question_templates import default_registry
from bentoserve.ui import app as ui_app

logger = logging.getLogger("bentoserve")

image = bentoml.images.Image(python_version="3.11").requirements_file("requirements.txt")


class DocumentIn(BaseModel):
    text: str = Field(..., min_length=1)
    source: Optional[str] = None
    id: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


@bentoml.asgi_app(ui_app, path="/ui")
@bentoml.service(
    image=image,
    traffic={"timeout": 300},
    resources={"cpu": "2"},
)
class RAGService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.ollama = OllamaClient(self.settings.ollama_host, self.settings.timeout)
        self.registry = ContextRegistry.load_or_create(
            self.settings.index_dir, embedding_model=self.settings.embedding_model
        )
        self.templates = default_registry()
        self._write_lock = threading.Lock()
        self.pipeline = RAGPipeline(
            registry=self.registry,
            templates=self.templates,
            embed_fn=self._embed,
            generate_fn=self._generate,
            stream_fn=self._stream,
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
            top_k=self.settings.top_k,
            min_score=self.settings.min_score,
        )
        logger.info(
            "Loaded %d chunks from %s (llm=%s, embed=%s)",
            len(self.registry),
            self.settings.index_dir,
            self.settings.llm_model,
            self.settings.embedding_model,
        )

    def _embed(self, texts: list[str]):
        return self.ollama.embed(self.settings.embedding_model, texts)

    def _generate(self, messages: list[dict[str, str]]) -> str:
        return self.ollama.chat(
            self.settings.llm_model,
            messages,
            temperature=self.settings.temperature,
            max_tokens=self.settings.max_tokens,
        )

    def _stream(self, messages: list[dict[str, str]]):
        return self.ollama.chat_stream(
            self.settings.llm_model,
            messages,
            temperature=self.settings.temperature,
            max_tokens=self.settings.max_tokens,
        )

    @bentoml.api
    def ask(
        self,
        question: str,
        template: str = "auto",
        top_k: Optional[int] = None,
        namespace: Optional[str] = None,
    ) -> dict:
        """Answer a question from the indexed documents."""
        try:
            return self.pipeline.ask(question, template, top_k, namespace).to_dict()
        except (KeyError, ValueError) as exc:
            raise InvalidArgument(str(exc)) from exc
        except OllamaError as exc:
            raise ServiceUnavailable(str(exc)) from exc

    @bentoml.api(route="/ask_stream")
    def ask_stream(
        self,
        question: str,
        template: str = "auto",
        top_k: Optional[int] = None,
        namespace: Optional[str] = None,
    ) -> Generator[str, None, None]:
        """Stream the answer as NDJSON events: meta, token..., done (or error)."""
        try:
            for event in self.pipeline.ask_stream(question, template, top_k, namespace):
                yield json.dumps(event, ensure_ascii=False) + "\n"
        except (KeyError, ValueError, OllamaError) as exc:
            message = exc.args[0] if exc.args else str(exc)
            kind = "ollama" if isinstance(exc, OllamaError) else "input"
            yield json.dumps({"type": "error", "kind": kind, "message": str(message)}, ensure_ascii=False) + "\n"

    @bentoml.api
    def retrieve(
        self,
        question: str,
        top_k: Optional[int] = None,
        namespace: Optional[str] = None,
    ) -> list[dict]:
        """Return the most relevant chunks without calling the LLM."""
        try:
            results = self.pipeline.retrieve(question, top_k, namespace)
        except OllamaError as exc:
            raise ServiceUnavailable(str(exc)) from exc
        return [r.to_dict() for r in results]

    @bentoml.api
    def ingest(
        self,
        documents: list[DocumentIn],
        namespace: str = DEFAULT_NAMESPACE,
        persist: bool = True,
    ) -> dict:
        """Clean, chunk, embed and add documents to the context registry."""
        try:
            with self._write_lock:
                stats = self.pipeline.ingest_texts(
                    [d.model_dump() for d in documents], namespace=namespace
                )
                if persist:
                    self.registry.save(self.settings.index_dir)
        except OllamaError as exc:
            raise ServiceUnavailable(str(exc)) from exc
        return {**stats, "total_chunks": len(self.registry)}

    @bentoml.api
    def sources(self) -> list[dict]:
        """Documents in the context registry, grouped by source and namespace."""
        return self.registry.sources()

    @bentoml.api
    def delete_source(self, source: str, namespace: Optional[str] = None) -> dict:
        """Remove every chunk of a source and persist the index."""
        with self._write_lock:
            removed = self.registry.remove_source(source, namespace)
            if removed:
                self.registry.save(self.settings.index_dir)
        return {"removed": removed, "total_chunks": len(self.registry)}

    @bentoml.api(route="/templates")
    def list_templates(self) -> list[dict]:
        """List the registered question templates."""
        return [
            {"name": t.name, "description": t.description, "keywords": list(t.keywords)}
            for t in self.templates.list()
        ]

    @bentoml.api
    def stats(self) -> dict:
        """Context registry size, configured models and Ollama health."""
        return {
            "chunks": len(self.registry),
            "dim": self.registry.dim,
            "namespaces": self.registry.namespaces(),
            "embedding_model": self.settings.embedding_model,
            "llm_model": self.settings.llm_model,
            "ollama": self._ollama_status(),
        }

    def _ollama_status(self) -> dict:
        try:
            installed = set(self.ollama.list_models())
        except OllamaError as exc:
            return {"reachable": False, "error": str(exc)}

        def has(name: str) -> bool:
            return name in installed or f"{name}:latest" in installed

        return {
            "reachable": True,
            "llm_ready": has(self.settings.llm_model),
            "embedding_ready": has(self.settings.embedding_model),
        }

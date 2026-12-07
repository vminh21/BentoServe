"""BentoML entry point.

Run with:  bentoml serve service:RAGService
"""

from __future__ import annotations

import logging
import threading
from typing import Optional

import bentoml
from bentoml.exceptions import InvalidArgument, ServiceUnavailable
from pydantic import BaseModel, Field

from bentoserve.config import get_settings
from bentoserve.context.registry import DEFAULT_NAMESPACE, ContextRegistry
from bentoserve.ollama_client import OllamaClient, OllamaError
from bentoserve.rag import RAGPipeline
from bentoserve.templates.question_templates import default_registry

logger = logging.getLogger("bentoserve")

image = bentoml.images.Image(python_version="3.11").requirements_file("requirements.txt")


class DocumentIn(BaseModel):
    text: str = Field(..., min_length=1)
    source: Optional[str] = None
    id: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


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

    @bentoml.api(route="/templates")
    def list_templates(self) -> list[dict]:
        """List the registered question templates."""
        return [
            {"name": t.name, "description": t.description, "keywords": list(t.keywords)}
            for t in self.templates.list()
        ]

    @bentoml.api
    def stats(self) -> dict:
        """Basic information about the context registry and models."""
        return {
            "chunks": len(self.registry),
            "dim": self.registry.dim,
            "namespaces": self.registry.namespaces(),
            "embedding_model": self.settings.embedding_model,
            "llm_model": self.settings.llm_model,
        }

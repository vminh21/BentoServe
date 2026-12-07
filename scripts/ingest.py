"""Build the context index offline.

    python scripts/ingest.py data/sample
    python scripts/ingest.py docs/ --namespace manual --reset
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bentoserve.config import get_settings  # noqa: E402
from bentoserve.context.registry import DEFAULT_NAMESPACE, ContextRegistry  # noqa: E402
from bentoserve.data.pipeline import process_directory  # noqa: E402
from bentoserve.ollama_client import OllamaClient  # noqa: E402


def main() -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1].strip())
    parser.add_argument("data_dir", type=Path, help="Folder with .md/.txt/.jsonl files")
    parser.add_argument("--index-dir", type=Path, default=settings.index_dir)
    parser.add_argument("--namespace", default=DEFAULT_NAMESPACE)
    parser.add_argument("--chunk-size", type=int, default=settings.chunk_size)
    parser.add_argument("--chunk-overlap", type=int, default=settings.chunk_overlap)
    parser.add_argument("--reset", action="store_true", help="Start from an empty index")
    args = parser.parse_args()

    started = time.perf_counter()
    chunks = process_directory(args.data_dir, args.chunk_size, args.chunk_overlap)
    if not chunks:
        print(f"No supported documents found in {args.data_dir}")
        return 1
    docs = len({c.doc_id for c in chunks})
    print(f"Processed {docs} documents into {len(chunks)} chunks")

    client = OllamaClient(settings.ollama_host, settings.timeout)
    print(f"Embedding with {settings.embedding_model} via {settings.ollama_host} ...")
    embeddings = client.embed(settings.embedding_model, [c.text for c in chunks])

    if args.reset:
        registry = ContextRegistry(embedding_model=settings.embedding_model)
    else:
        registry = ContextRegistry.load_or_create(
            args.index_dir, embedding_model=settings.embedding_model
        )
    added = registry.add(chunks, embeddings, namespace=args.namespace)
    registry.save(args.index_dir)

    elapsed = time.perf_counter() - started
    print(
        f"Added {added} new chunks ({len(chunks) - added} updated). "
        f"Index now holds {len(registry)} chunks, dim={registry.dim}. "
        f"Saved to {args.index_dir} in {elapsed:.1f}s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

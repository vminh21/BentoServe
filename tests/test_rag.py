from pathlib import Path

from bentoserve.context.registry import ContextRegistry
from bentoserve.data.pipeline import process_directory
from bentoserve.rag import NO_CONTEXT_ANSWER, RAGPipeline
from bentoserve.templates.question_templates import default_registry
from tests.fakes import fake_embed

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample"


def build(min_score=None):
    captured = {}

    def generate(messages):
        captured["messages"] = messages
        return "ok"

    pipe = RAGPipeline(
        ContextRegistry(), default_registry(), fake_embed, generate,
        chunk_size=40, chunk_overlap=10, top_k=2, min_score=min_score,
    )
    return pipe, captured


def test_sample_data_is_processed():
    chunks = process_directory(SAMPLE, 40, 10)
    assert len(chunks) > 3
    assert all(c.text for c in chunks)


def test_ask_end_to_end():
    pipe, captured = build()
    stats = pipe.ingest_texts([
        {"text": "Adaptive batching gom nhiều request thành batch.", "source": "a"},
        {"text": "Bento là gói triển khai tạo bởi bentoml build.", "source": "b"},
    ])
    assert stats == {"documents": 2, "chunks": 2, "added": 2}
    answer = pipe.ask("Bento là gì?")
    assert answer.answer == "ok"
    assert answer.template == "factoid"
    assert answer.contexts[0].chunk.source == "b"
    assert "[1] Bento là gói" in captured["messages"][1]["content"]


def test_ingest_is_idempotent():
    pipe, _ = build()
    items = [{"text": "một hai ba", "source": "x"}]
    pipe.ingest_texts(items)
    assert pipe.ingest_texts(items)["added"] == 0
    assert len(pipe.registry) == 1


def test_no_context_skips_llm():
    pipe, captured = build(min_score=0.99)
    pipe.ingest_texts([{"text": "hoàn toàn khác", "source": "x"}])
    answer = pipe.ask("BentoML là gì?")
    assert answer.answer == NO_CONTEXT_ANSWER
    assert "messages" not in captured


def test_ask_stream_events_and_timings():
    pipe, _ = build()
    pipe.stream_fn = lambda messages: iter(["Bento ", "là ", "gói [1]."])
    pipe.ingest_texts([{"text": "Bento là gói triển khai.", "source": "b"}])
    events = list(pipe.ask_stream("Bento là gì?"))
    assert events[0]["type"] == "meta"
    assert events[0]["template"] == "factoid"
    assert events[0]["messages"][0]["role"] == "system"
    assert "".join(e["text"] for e in events if e["type"] == "token") == "Bento là gói [1]."
    done = events[-1]
    assert done["type"] == "done" and not done["no_context"]
    assert {"embed_ms", "search_ms", "generate_ms", "first_token_ms"} <= set(done["timings"])


def test_ask_stream_without_context():
    pipe, _ = build(min_score=0.99)
    pipe.ingest_texts([{"text": "khác hẳn", "source": "x"}])
    events = list(pipe.ask_stream("BentoML là gì?"))
    assert events[0]["contexts"] == []
    assert events[1]["text"] == NO_CONTEXT_ANSWER
    assert events[-1]["no_context"] is True

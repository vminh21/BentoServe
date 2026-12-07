import numpy as np
import pytest

from bentoserve.context.registry import ContextRegistry
from bentoserve.data.chunker import Chunk


def make_chunk(i, text=None):
    return Chunk(id=f"c{i}", doc_id="d", text=text or f"t{i}", source="s", position=i)


def test_search_orders_by_cosine():
    reg = ContextRegistry()
    reg.add([make_chunk(0), make_chunk(1), make_chunk(2)], np.eye(3))
    results = reg.search(np.array([0.1, 1.0, 0.0]), top_k=2)
    assert [r.chunk.id for r in results] == ["c1", "c0"]
    assert results[0].score > results[1].score


def test_replace_existing_and_in_batch_duplicates():
    reg = ContextRegistry()
    assert reg.add([make_chunk(0), make_chunk(1)], np.eye(2)) == 2
    added = reg.add(
        [make_chunk(1, "new"), make_chunk(2), make_chunk(2, "dup")],
        np.array([[1.0, 0], [0, 1.0], [1.0, 1.0]]),
    )
    assert added == 1
    assert len(reg) == 3
    top = reg.search(np.array([1.0, 0]), top_k=3)
    assert {r.chunk.id for r in top[:2]} == {"c0", "c1"}
    assert reg.search(np.array([1.0, 1.0]), top_k=1)[0].chunk.text == "dup"


def test_namespace_filter_and_min_score():
    reg = ContextRegistry()
    reg.add([make_chunk(0)], np.array([[1.0, 0]]), namespace="a")
    reg.add([make_chunk(1)], np.array([[0.0, 1]]), namespace="b")
    assert [r.chunk.id for r in reg.search(np.array([1.0, 0]), namespace="b")] == ["c1"]
    assert reg.search(np.array([1.0, 0]), min_score=0.5)[0].chunk.id == "c0"
    assert len(reg.search(np.array([1.0, 0]), min_score=0.5)) == 1


def test_dim_mismatch():
    reg = ContextRegistry()
    reg.add([make_chunk(0)], np.ones((1, 3)))
    with pytest.raises(ValueError):
        reg.add([make_chunk(1)], np.ones((1, 4)))
    with pytest.raises(ValueError):
        reg.search(np.ones(4))


def test_save_load_roundtrip(tmp_path):
    reg = ContextRegistry(embedding_model="m")
    reg.add([make_chunk(0, "tiếng việt"), make_chunk(1)], np.eye(2), namespace="x")
    reg.save(tmp_path)
    loaded = ContextRegistry.load(tmp_path)
    assert len(loaded) == 2
    assert loaded.embedding_model == "m"
    assert loaded.namespaces() == {"x": 2}
    assert loaded.search(np.array([1.0, 0]), top_k=1)[0].chunk.text == "tiếng việt"
    with pytest.raises(ValueError):
        ContextRegistry.load_or_create(tmp_path, embedding_model="other")


def test_clear_namespace():
    reg = ContextRegistry()
    reg.add([make_chunk(0)], np.array([[1.0, 0]]), namespace="a")
    reg.add([make_chunk(1)], np.array([[0.0, 1]]), namespace="b")
    assert reg.clear("a") == 1
    assert len(reg) == 1
    assert reg.search(np.array([0.0, 1]))[0].chunk.id == "c1"
    reg.add([make_chunk(2)], np.array([[1.0, 0]]))
    assert reg.search(np.array([1.0, 0]))[0].chunk.id == "c2"


def test_sources_and_remove_source():
    reg = ContextRegistry()
    a0 = Chunk(id="a:0", doc_id="a", text="x y", source="a.md", position=0, metadata={"title": "A"})
    a1 = Chunk(id="a:1", doc_id="a", text="z", source="a.md", position=1, metadata={"title": "A"})
    b0 = Chunk(id="b:0", doc_id="b", text="w", source="b.md", position=0)
    reg.add([a0, a1, b0], np.eye(3))
    listing = reg.sources()
    assert [(s["source"], s["chunks"], s["words"]) for s in listing] == [("a.md", 2, 3), ("b.md", 1, 1)]
    assert listing[0]["title"] == "A"
    assert reg.remove_source("a.md") == 2
    assert len(reg) == 1
    assert reg.search(np.array([0, 0, 1.0]))[0].chunk.id == "b:0"
    assert reg.remove_source("missing") == 0

import pytest

from bentoserve.data.chunker import chunk_document, split_words
from bentoserve.data.loader import Document, load_directory
from bentoserve.data.pipeline import process_directory


def test_split_words_with_overlap():
    text = " ".join(str(i) for i in range(10))
    assert split_words(text, 4, 1) == ["0 1 2 3", "3 4 5 6", "6 7 8 9"]


def test_short_text_is_single_chunk():
    assert split_words("a b c", 10, 2) == ["a b c"]


def test_invalid_overlap():
    with pytest.raises(ValueError):
        split_words("a b", 3, 3)


def test_chunk_ids_are_stable():
    doc = Document(id="d1", text="a b c d e f", source="s")
    chunks = chunk_document(doc, 3, 0)
    assert [c.id for c in chunks] == ["d1:0", "d1:1"]
    assert all(c.source == "s" for c in chunks)


def test_load_and_process_directory(tmp_path):
    (tmp_path / "a.md").write_text("# Xin chào\n\nnội dung", encoding="utf-8")
    (tmp_path / "b.jsonl").write_text(
        '{"text": "dòng một", "source": "x"}\n\n{"text": "dòng hai"}\n', encoding="utf-8"
    )
    (tmp_path / "ignored.pdf").write_bytes(b"%PDF")
    docs = load_directory(tmp_path)
    assert len(docs) == 3
    chunks = process_directory(tmp_path, 50, 10)
    assert {c.text for c in chunks} == {"Xin chào nội dung", "dòng một", "dòng hai"}

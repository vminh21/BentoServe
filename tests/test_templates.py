import pytest

from bentoserve.templates.question_templates import QuestionTemplate, default_registry


@pytest.mark.parametrize(
    "question,expected",
    [
        ("BentoML là gì?", "factoid"),
        ("So sánh adaptive batching và batch thường", "compare"),
        ("Tóm tắt tài liệu về RAG", "summarize"),
        ("Làm thế nào để build một Bento?", "step_by_step"),
        ("How to tune a RAG system?", "step_by_step"),
        ("Kể thêm về model store", "default"),
    ],
)
def test_detect(question, expected):
    assert default_registry().detect(question).name == expected


def test_resolve_explicit_and_unknown():
    reg = default_registry()
    assert reg.resolve("BentoML là gì?", "summarize").name == "summarize"
    with pytest.raises(KeyError):
        reg.resolve("x", "nope")


def test_render_numbers_contexts():
    messages = default_registry().get("default").render("Q?", ["một", "hai"])
    assert messages[0]["role"] == "system"
    assert "[1] một" in messages[1]["content"]
    assert "[2] hai" in messages[1]["content"]
    assert messages[1]["content"].endswith("CÂU HỎI: Q?")


def test_register_custom_template():
    reg = default_registry()
    reg.register(QuestionTemplate("code", "Code", "Trả lời bằng code.", ("đoạn code",)))
    assert reg.detect("Viết đoạn code gọi API").name == "code"
    with pytest.raises(KeyError):
        reg.register(QuestionTemplate("code", "", ""))

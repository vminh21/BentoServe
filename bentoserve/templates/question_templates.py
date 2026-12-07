"""Question templates: turn (question, retrieved contexts) into chat messages.

Each template owns a system prompt, a user prompt pattern and a list of
trigger keywords. ``TemplateRegistry.detect`` picks a template from the
question text when the caller does not name one.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Sequence

BASE_SYSTEM = (
    "Bạn là trợ lý hỏi đáp. Chỉ trả lời dựa trên phần NGỮ CẢNH được cung cấp. "
    "Nếu ngữ cảnh không có thông tin, hãy nói rõ là không tìm thấy trong tài liệu. "
    "Trả lời bằng cùng ngôn ngữ với câu hỏi. Khi dùng thông tin từ một đoạn, "
    "ghi số đoạn trong ngoặc vuông, ví dụ [1]."
)


@dataclass(frozen=True)
class QuestionTemplate:
    name: str
    description: str
    instruction: str
    keywords: tuple[str, ...] = field(default_factory=tuple)
    system: str = BASE_SYSTEM
    user_format: str = (
        "NGỮ CẢNH:\n{context}\n\nYÊU CẦU: {instruction}\n\nCÂU HỎI: {question}"
    )

    def format_context(self, contexts: Sequence[str]) -> str:
        if not contexts:
            return "(không có ngữ cảnh phù hợp)"
        return "\n\n".join(f"[{i}] {text}" for i, text in enumerate(contexts, start=1))

    def render(self, question: str, contexts: Sequence[str]) -> list[dict[str, str]]:
        user = self.user_format.format(
            context=self.format_context(contexts),
            instruction=self.instruction,
            question=question.strip(),
        )
        return [
            {"role": "system", "content": self.system},
            {"role": "user", "content": user},
        ]


DEFAULT_TEMPLATES: tuple[QuestionTemplate, ...] = (
    QuestionTemplate(
        name="default",
        description="Trả lời chung, ngắn gọn, có trích dẫn.",
        instruction="Trả lời ngắn gọn, chính xác.",
    ),
    QuestionTemplate(
        name="factoid",
        description="Câu hỏi tra cứu một sự kiện, định nghĩa, con số.",
        instruction="Trả lời trực tiếp trong một đến hai câu, nêu đúng thông tin được hỏi.",
        keywords=(
            "là gì", "là ai", "bao nhiêu", "khi nào", "ở đâu", "nghĩa là",
            "what is", "who is", "how many", "when", "where", "define",
        ),
    ),
    QuestionTemplate(
        name="summarize",
        description="Tóm tắt một chủ đề từ các đoạn tài liệu.",
        instruction="Tóm tắt các ý chính thành gạch đầu dòng, mỗi ý một dòng.",
        keywords=("tóm tắt", "tổng quan", "tổng hợp", "summarize", "summary", "overview"),
    ),
    QuestionTemplate(
        name="compare",
        description="So sánh hai hoặc nhiều đối tượng.",
        instruction=(
            "So sánh các đối tượng được hỏi theo từng tiêu chí, nêu điểm giống và khác."
        ),
        keywords=("so sánh", "khác nhau", "giống nhau", "khác gì", "compare", " vs ", "versus", "difference"),
    ),
    QuestionTemplate(
        name="step_by_step",
        description="Hướng dẫn các bước thực hiện.",
        instruction="Trả lời dưới dạng các bước đánh số, theo đúng thứ tự thực hiện.",
        keywords=("làm sao", "làm thế nào", "cách", "hướng dẫn", "các bước", "how to", "how do", "steps"),
    ),
)


def _normalize(text: str) -> str:
    return f" {unicodedata.normalize('NFC', text).lower().strip()} "


class TemplateRegistry:
    def __init__(self, templates: Sequence[QuestionTemplate] = (), default: str = "default"):
        self._templates: dict[str, QuestionTemplate] = {}
        self.default_name = default
        for template in templates:
            self.register(template)

    def register(self, template: QuestionTemplate, overwrite: bool = False) -> None:
        if not re.fullmatch(r"[a-z0-9_]+", template.name):
            raise ValueError(f"Invalid template name: {template.name!r}")
        if template.name in self._templates and not overwrite:
            raise KeyError(f"Template {template.name!r} already registered")
        self._templates[template.name] = template

    def get(self, name: str) -> QuestionTemplate:
        try:
            return self._templates[name]
        except KeyError:
            raise KeyError(
                f"Unknown template {name!r}. Available: {', '.join(self.names())}"
            ) from None

    def names(self) -> list[str]:
        return list(self._templates)

    def list(self) -> list[QuestionTemplate]:
        return list(self._templates.values())

    def detect(self, question: str) -> QuestionTemplate:
        """Pick the template whose keywords match the question best.

        Longer keyword matches win, so "so sánh" beats a generic "cách".
        Falls back to the default template.
        """
        q = _normalize(question)
        best: QuestionTemplate | None = None
        best_score = 0
        for template in self._templates.values():
            score = max((len(k) for k in template.keywords if k in q), default=0)
            if score > best_score:
                best, best_score = template, score
        return best or self.get(self.default_name)

    def resolve(self, question: str, name: str | None = None) -> QuestionTemplate:
        if name and name != "auto":
            return self.get(name)
        return self.detect(question)


def default_registry() -> TemplateRegistry:
    return TemplateRegistry(DEFAULT_TEMPLATES)

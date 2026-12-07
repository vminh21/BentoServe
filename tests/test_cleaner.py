import unicodedata

from bentoserve.data.cleaner import clean_text


def test_normalizes_vietnamese_to_nfc():
    decomposed = unicodedata.normalize("NFD", "Tiếng Việt")
    assert clean_text(decomposed) == "Tiếng Việt"
    assert unicodedata.is_normalized("NFC", clean_text(decomposed))


def test_strips_markdown_and_whitespace():
    raw = "# Tiêu đề\n\n- **đậm**   và [liên kết](http://x.y)\n\n\n\n<b>html</b>"
    assert clean_text(raw) == "Tiêu đề\n\nđậm và liên kết\n\nhtml"


def test_keep_markdown_when_disabled():
    assert clean_text("**a**", strip_markdown=False) == "**a**"


def test_empty_input():
    assert clean_text("   \n\t ") == ""


def test_keeps_identifiers_with_underscores():
    assert clean_text("Dùng `max_batch_size` và *nghiêng* hoặc _nghiêng_") == (
        "Dùng max_batch_size và nghiêng hoặc nghiêng"
    )


def test_html_tags_removed_but_placeholders_kept():
    raw = '<div class="x">Bỏ <b>thẻ</b><br/><!-- note --></div> giữ `<think>` và <doc_id>:<vị trí>'
    assert clean_text(raw) == "Bỏ thẻ giữ <think> và <doc_id>:<vị trí>"

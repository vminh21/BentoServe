"""Text normalisation applied before chunking.

Vietnamese text often arrives in mixed Unicode forms (NFC vs NFD), which
breaks both exact matching and tokenisation. Everything is normalised to NFC.
"""

from __future__ import annotations

import re
import unicodedata

_CODE_FENCE = re.compile(r"```.*?```", re.DOTALL)
# Only real HTML tags are removed. Placeholders such as <think>, <doc_id> or
# <endpoint> are part of the text and must survive.
_HTML_TAGS = (
    "a|abbr|article|aside|audio|b|blockquote|body|br|button|caption|center|cite|code|"
    "col|colgroup|dd|del|details|div|dl|dt|em|figcaption|figure|font|footer|form|"
    "h[1-6]|head|header|hr|html|i|iframe|img|input|ins|kbd|label|li|link|main|mark|"
    "meta|nav|ol|option|p|picture|pre|q|s|section|select|small|source|span|strong|"
    "sub|summary|sup|table|tbody|td|textarea|tfoot|th|thead|title|tr|u|ul|video"
)
_HTML_TAG = re.compile(
    rf"<!--.*?-->|</?(?:{_HTML_TAGS})(?:\s[^<>]*)?/?>", re.IGNORECASE | re.DOTALL
)
_MD_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_MD_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_MD_HEADING = re.compile(r"^[ \t]{0,3}#{1,6}[ \t]*", re.MULTILINE)
# Bold/italic markers and backticks. A single "_" or "*" is only removed when
# it wraps a word, so identifiers like max_batch_size survive.
_MD_EMPHASIS = re.compile(r"\*\*|__(?=\S)|(?<=\S)__|`|(?<![\w*])[*_](?=\S)|(?<=\S)[*_](?![\w*])")
_MD_LIST = re.compile(r"^[ \t]*([-*+]|\d+\.)[ \t]+", re.MULTILINE)
_CONTROL = re.compile(r"[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]")
_SPACES = re.compile(r"[ \t ]+")
_BLANK_LINES = re.compile(r"\n{3,}")


def clean_text(text: str, strip_markdown: bool = True, drop_code: bool = False) -> str:
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _CONTROL.sub("", text)
    if strip_markdown:
        if drop_code:
            text = _CODE_FENCE.sub(" ", text)
        text = _HTML_TAG.sub(" ", text)
        text = _MD_IMAGE.sub(" ", text)
        text = _MD_LINK.sub(r"\1", text)
        text = _MD_HEADING.sub("", text)
        text = _MD_LIST.sub("", text)
        text = _MD_EMPHASIS.sub("", text)
    text = _SPACES.sub(" ", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    text = _BLANK_LINES.sub("\n\n", text)
    return text.strip()

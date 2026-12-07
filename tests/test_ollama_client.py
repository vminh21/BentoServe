from bentoserve.ollama_client import strip_think


def run(pieces):
    return "".join(strip_think(pieces))


def test_passthrough():
    assert run(["Xin ", "chào"]) == "Xin chào"


def test_drops_leading_think_block_split_across_pieces():
    assert run(["<thi", "nk>lý do", " dài</th", "ink>\n\nĐáp ", "án"]) == "Đáp án"


def test_short_answer_that_looks_like_tag_prefix():
    assert run(["<"]) == "<"
    assert run(["<b", "> đậm"]) == "<b> đậm"


def test_think_not_at_start_is_kept():
    assert run(["a <think>x</think>"]) == "a <think>x</think>"

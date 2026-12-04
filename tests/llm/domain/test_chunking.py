from app.llm.domain.chunking import split_text


def test_short_text_is_a_single_chunk() -> None:
    assert split_text("abc", max_chars=10) == ["abc"]


def test_paragraphs_are_packed_without_exceeding_the_limit() -> None:
    text = "aaaa\n\nbbbb\n\ncccc"
    chunks = split_text(text, max_chars=10)
    assert chunks == ["aaaa\n\nbbbb", "cccc"]
    assert all(len(c) <= 10 for c in chunks)


def test_a_paragraph_longer_than_the_limit_is_hard_split() -> None:
    chunks = split_text("x" * 25, max_chars=10)
    assert [len(c) for c in chunks] == [10, 10, 5]


def test_no_content_is_lost() -> None:
    text = "\n\n".join(["p" * 7] * 9)
    assert "".join(split_text(text, max_chars=20)).replace("\n", "") == text.replace("\n", "")

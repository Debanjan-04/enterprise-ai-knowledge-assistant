import pytest

from backend.app.chunking_service import chunk_text


def test_chunk_text_returns_no_chunks_for_blank_text() -> None:
    assert chunk_text("   ") == []


def test_chunk_text_splits_long_text_with_overlap() -> None:
    chunks = chunk_text("A" * 120, chunk_size=50, chunk_overlap=10)

    assert len(chunks) == 3
    assert chunks[0].chunk_index == 0
    assert chunks[1].chunk_index == 1
    assert chunks[2].chunk_index == 2
    assert chunks[0].content == "A" * 50
    assert chunks[1].content == "A" * 50
    assert chunks[2].content == "A" * 40


def test_chunk_text_rejects_invalid_overlap() -> None:
    with pytest.raises(ValueError, match="smaller than chunk_size"):
        chunk_text("test text", chunk_size=100, chunk_overlap=100)


def test_chunk_text_rejects_invalid_chunk_size() -> None:
    with pytest.raises(ValueError, match="greater than zero"):
        chunk_text("test text", chunk_size=0, chunk_overlap=0)

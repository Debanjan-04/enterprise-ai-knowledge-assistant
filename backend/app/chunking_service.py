import re
from dataclasses import dataclass

from backend.app.config import get_settings


@dataclass(frozen=True)
class TextChunk:
    """A retrievable portion of an extracted document."""

    chunk_index: int
    content: str


def chunk_text(
    text: str,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[TextChunk]:
    """Split text into overlapping, readable chunks for vector search."""
    settings = get_settings()
    chunk_size = settings.chunk_size if chunk_size is None else chunk_size
    chunk_overlap = (
        settings.chunk_overlap if chunk_overlap is None else chunk_overlap
    )

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be at least zero and smaller than chunk_size.")

    normalized_text = re.sub(r"\s+", " ", text).strip()
    if not normalized_text:
        return []

    chunks: list[TextChunk] = []
    start = 0

    while start < len(normalized_text):
        proposed_end = min(start + chunk_size, len(normalized_text))
        end = _find_readable_boundary(normalized_text, start, proposed_end)

        content = normalized_text[start:end].strip()
        if content:
            chunks.append(TextChunk(chunk_index=len(chunks), content=content))

        if end >= len(normalized_text):
            break

        start = end - chunk_overlap
        while start < len(normalized_text) and normalized_text[start].isspace():
            start += 1

    return chunks


def _find_readable_boundary(text: str, start: int, proposed_end: int) -> int:
    """Prefer a sentence or word boundary near the desired end position."""
    if proposed_end >= len(text):
        return len(text)

    minimum_boundary = start + (proposed_end - start) // 2
    sentence_boundaries = [
        text.rfind(marker, minimum_boundary, proposed_end)
        for marker in (". ", "! ", "? ")
    ]
    best_sentence_boundary = max(sentence_boundaries)

    if best_sentence_boundary != -1:
        return best_sentence_boundary + 1

    word_boundary = text.rfind(" ", minimum_boundary, proposed_end)
    if word_boundary != -1:
        return word_boundary

    return proposed_end

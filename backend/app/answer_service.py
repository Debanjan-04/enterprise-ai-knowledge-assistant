from dataclasses import dataclass

from backend.app.config import get_settings
from backend.app.vector_store import RetrievedChunk, VectorStore, VectorStoreError


class AnswerGenerationError(RuntimeError):
    """Raised when a grounded answer cannot be generated."""


@dataclass(frozen=True)
class AnswerSource:
    """A document passage used to ground an answer."""

    document_name: str
    chunk_index: int
    excerpt: str


@dataclass(frozen=True)
class AnswerResult:
    """A grounded answer and the passages that support it."""

    answer: str
    sources: list[AnswerSource]


def answer_question(question: str) -> AnswerResult:
    """Answer a question using only relevant passages from uploaded documents."""
    cleaned_question = question.strip()
    if not cleaned_question:
        raise AnswerGenerationError("Please enter a question.")

    try:
        vector_store = VectorStore()
        retrieved_chunks = vector_store.search(cleaned_question)
    except VectorStoreError as error:
        raise AnswerGenerationError(str(error)) from error

    if not retrieved_chunks:
        return AnswerResult(
            answer=(
                "I could not find relevant information in the uploaded documents. "
                "Please upload a document or ask a more specific question."
            ),
            sources=[],
        )

    context = _build_context(retrieved_chunks)
    settings = get_settings()

    try:
        response = vector_store.openai_client.responses.create(
            model=settings.openai_model,
            instructions=(
                "You are an enterprise knowledge assistant. Answer only from the "
                "provided document passages. If the passages do not contain the "
                "answer, say that clearly. Do not invent facts. Keep the answer "
                "concise and cite supporting passages with the format "
                "[Document name, chunk N]."
            ),
            input=(
                f"Question:\n{cleaned_question}\n\n"
                f"Document passages:\n{context}\n\n"
                "Answer the question using only these passages."
            ),
        )
    except Exception as error:
        raise AnswerGenerationError(
            "Could not generate an answer. Check your API key, model access, and billing."
        ) from error

    answer = response.output_text.strip()
    if not answer:
        raise AnswerGenerationError("The language model returned an empty answer.")

    return AnswerResult(
        answer=answer,
        sources=[
            AnswerSource(
                document_name=chunk.document_name,
                chunk_index=chunk.chunk_index,
                excerpt=chunk.content,
            )
            for chunk in retrieved_chunks
        ],
    )


def _build_context(chunks: list[RetrievedChunk]) -> str:
    """Format retrieved passages with labels the model can cite."""
    return "\n\n".join(
        (
            f"[{chunk.document_name}, chunk {chunk.chunk_index}]\n"
            f"{chunk.content}"
        )
        for chunk in chunks
    )

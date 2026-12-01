from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.app.answer_service import AnswerGenerationError, answer_question
from backend.app.chunking_service import chunk_text
from backend.app.config import get_settings
from backend.app.document_service import DocumentExtractionError, extract_text_from_file
from backend.app.vector_store import VectorStore, VectorStoreError

from typing import Literal


class ChatMessage(BaseModel):
    """One safe, short message from the current browser conversation."""

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4_000)


class QuestionRequest(BaseModel):
    """The question and recent chat context submitted by the user interface."""

    question: str = Field(
        min_length=1,
        max_length=2_000,
        description="A question about uploaded documents.",
    )
    history: list[ChatMessage] = Field(default_factory=list, max_length=6)

app = FastAPI(
    title="Enterprise AI Knowledge Assistant API",
    version="0.1.0",
    description="Backend API for a retrieval-augmented knowledge assistant.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Health"])
def root() -> dict[str, str]:
    """Provide a simple response for browsers and uptime checks."""
    return {"message": "Enterprise AI Knowledge Assistant API is running"}


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    """Confirm that the API process is available."""
    return {"status": "healthy"}


@app.post("/documents", status_code=status.HTTP_201_CREATED, tags=["Documents"])
async def upload_document(file: UploadFile = File(...)) -> dict[str, str | int]:
    """Validate, extract, chunk, and store one document in the local knowledge base."""
    settings = get_settings()

    if not file.filename:
        raise HTTPException(status_code=400, detail="A file name is required.")

    safe_filename = Path(file.filename).name
    file_extension = Path(safe_filename).suffix.lower()

    if file_extension not in settings.allowed_extensions:
        allowed = ", ".join(sorted(settings.allowed_extensions))
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed types: {allowed}",
        )

    file_contents = await file.read(settings.max_upload_size_bytes + 1)
    await file.close()

    if len(file_contents) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File is too large. Maximum size is {settings.max_upload_size_mb} MB.",
        )

    settings.upload_directory.mkdir(parents=True, exist_ok=True)
    temporary_path = settings.upload_directory / f"{uuid4()}-{safe_filename}"
    temporary_path.write_bytes(file_contents)

    try:
        extracted_text = extract_text_from_file(temporary_path)
        chunks = chunk_text(extracted_text)
        document_id = VectorStore().add_document(
            document_name=safe_filename,
            chunks=chunks,
        )
    except DocumentExtractionError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except VectorStoreError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    finally:
        temporary_path.unlink(missing_ok=True)

    return {
        "message": "Document indexed successfully.",
        "document_id": document_id,
        "document_name": safe_filename,
        "chunks_created": len(chunks),
    }


@app.post("/questions", tags=["Questions"])
def ask_question(request: QuestionRequest) -> dict[str, str | list[dict[str, str | int]]]:
    """Answer a question using retrieved passages from uploaded documents."""
    try:
        result = answer_question(
    request.question,
    [message.model_dump() for message in request.history],
)
    except AnswerGenerationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    return {
        "answer": result.answer,
        "sources": [
            {
                "document_name": source.document_name,
                "chunk_index": source.chunk_index,
                "excerpt": source.excerpt,
            }
            for source in result.sources
        ],
    }
@app.delete("/documents/{document_id}", tags=["Documents"])
def delete_document(document_id: str) -> dict[str, str]:
    """Remove every indexed chunk belonging to one document."""
    try:
        VectorStore().delete_document(document_id)
    except VectorStoreError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    return {
        "message": "Document removed from the knowledge base.",
        "document_id": document_id,
    }

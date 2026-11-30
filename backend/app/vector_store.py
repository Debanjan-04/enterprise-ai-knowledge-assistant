from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import chromadb
from openai import OpenAI

from backend.app.chunking_service import TextChunk
from backend.app.config import get_settings


COLLECTION_NAME = "enterprise_knowledge"
EMBEDDING_MODEL = "text-embedding-3-small"


class VectorStoreError(RuntimeError):
    """Raised when the local knowledge base cannot be used."""


@dataclass(frozen=True)
class RetrievedChunk:
    """A relevant chunk returned from the knowledge base."""

    content: str
    document_id: str
    document_name: str
    chunk_index: int
    distance: float


class VectorStore:
    """Store document chunks locally in Chroma and retrieve relevant passages."""

    def __init__(self) -> None:
        self.settings = get_settings()

        if not self.settings.openai_api_key:
            raise VectorStoreError(
                "OPENAI_API_KEY is missing. Add it to your local .env file."
            )

        Path(self.settings.chroma_directory).mkdir(parents=True, exist_ok=True)

        self.openai_client = OpenAI(api_key=self.settings.openai_api_key)
        self.chroma_client = chromadb.PersistentClient(
            path=str(self.settings.chroma_directory)
        )
        self.collection = self.chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"description": "Enterprise knowledge assistant document chunks"},
        )

    def add_document(
        self,
        document_name: str,
        chunks: list[TextChunk],
    ) -> str:
        """Embed and store all chunks from one uploaded document."""
        if not chunks:
            raise VectorStoreError("Cannot store a document with no text chunks.")

        document_id = str(uuid4())
        contents = [chunk.content for chunk in chunks]
        embeddings = self._create_embeddings(contents)

        chunk_ids = [f"{document_id}-{chunk.chunk_index}" for chunk in chunks]
        metadatas = [
            {
                "document_id": document_id,
                "document_name": document_name,
                "chunk_index": chunk.chunk_index,
            }
            for chunk in chunks
        ]

        self.collection.add(
            ids=chunk_ids,
            documents=contents,
            metadatas=metadatas,
            embeddings=embeddings,
        )

        return document_id

    def search(self, question: str, limit: int = 4) -> list[RetrievedChunk]:
        """Return the most relevant stored chunks for a question."""
        cleaned_question = question.strip()
        if not cleaned_question:
            return []

        question_embedding = self._create_embeddings([cleaned_question])[0]
        results = self.collection.query(
            query_embeddings=[question_embedding],
            n_results=limit,
            include=["documents", "metadatas", "distances"],
        )

        documents = results["documents"][0]
        metadatas = results["metadatas"][0]
        distances = results["distances"][0]

        return [
            RetrievedChunk(
                content=document,
                document_id=str(metadata["document_id"]),
                document_name=str(metadata["document_name"]),
                chunk_index=int(metadata["chunk_index"]),
                distance=float(distance),
            )
            for document, metadata, distance in zip(documents, metadatas, distances)
        ]

    def delete_document(self, document_id: str) -> None:
        """Delete all stored chunks that belong to one document."""
        self.collection.delete(where={"document_id": document_id})

    def _create_embeddings(self, texts: list[str]) -> list[list[float]]:
        """Create OpenAI embeddings while keeping API details in one place."""
        try:
            response = self.openai_client.embeddings.create(
                model=EMBEDDING_MODEL,
                input=texts,
            )
        except Exception as error:
            raise VectorStoreError(
                "Could not create embeddings. Check your API key and API billing."
            ) from error

        return [item.embedding for item in response.data]

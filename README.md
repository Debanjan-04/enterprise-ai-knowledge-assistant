# Enterprise AI Knowledge Assistant

A local Retrieval-Augmented Generation (RAG) application that lets users upload internal PDF, DOCX, and TXT documents, then ask grounded questions with source citations.

This MVP runs AI models locally with Ollama—no API key, API credits, or cloud LLM account required.

## What it does

- Uploads PDF, DOCX, and TXT files
- Extracts readable text and splits it into overlapping chunks
- Creates local embeddings with Ollama
- Stores vectors locally with ChromaDB
- Retrieves relevant passages for every question
- Generates locally grounded answers with source citations
- Supports short conversation context
- Lets users delete indexed documents
- Removes original uploads after indexing
- Includes tests, Docker support, GitHub Actions, and a demo workflow

## Architecture

```mermaid
flowchart LR
    U[User] --> UI[Streamlit UI :8501]
    UI --> API[FastAPI API :8000]

    API --> V[Upload validation]
    V --> E[Text extraction<br/>PDF / DOCX / TXT]
    E --> C[Chunking]
    C --> EM[Ollama embeddings<br/>nomic-embed-text]
    EM --> DB[(Chroma local vector store)]

    API --> Q[Question endpoint]
    Q --> R[Similarity retrieval]
    DB --> R
    R --> L[Ollama local LLM<br/>Qwen3 4B]
    L --> S[Answer with citations]
    S --> UI
```

## Tech stack

- Python 3.11
- FastAPI
- Streamlit
- Ollama
- Qwen3 4B Instruct
- Nomic Embed Text
- ChromaDB
- PyPDF and python-docx
- Pytest
- Docker and Docker Compose

## Local setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/enterprise-ai-knowledge-assistant.git
cd enterprise-ai-knowledge-assistant
```

### 2. Install Ollama and local models

Install [Ollama for macOS](https://ollama.com/download), then download the models:

```bash
ollama pull nomic-embed-text
ollama pull qwen3:4b-instruct
```

Keep the Ollama app running while using the project.

### 3. Create the Python environment

```bash
make install
```

### 4. Configure local settings

```bash
cp .env.example .env
```

No API key is required.

### 5. Run the application

In the first terminal:

```bash
make api
```

In a second terminal:

```bash
make ui
```

Open <http://localhost:8501>.

FastAPI's interactive API documentation is at <http://localhost:8000/docs>.

## Run with Docker

Docker Desktop and Ollama must both be running.

```bash
docker compose up --build
```

Open <http://localhost:8501>.

The Docker API container connects to Ollama running on your Mac. Chroma data persists in a Docker volume.

To stop the stack:

```bash
docker compose down
```

## Run tests

```bash
make test
```

## Demo script

1. Start Ollama, the FastAPI backend, and Streamlit UI.
2. Upload a policy, handbook, résumé, or product document.
3. Ask a question answered by that document.
4. Show the grounded response, document name, chunk number, and source excerpt.
5. Ask a follow-up question to demonstrate conversation context.
6. Delete the indexed document and show that its information is no longer retrieved.

Example test document:

```text
Acme Corp employees may work remotely up to three days per week with manager approval. Expense reports must be submitted within 30 days of purchase.
```

Example question:

```text
How many remote days may employees work each week?
```

## Security and document handling

- No API key or cloud LLM account is required.
- Models, document embeddings, and questions remain on the local computer.
- Uploads are limited to PDF, DOCX, and TXT.
- Files are limited to 10 MB by default.
- Filenames are sanitized before temporary storage.
- Original uploaded files are removed after extraction.
- Source text is escaped before display.
- The MVP does not include authentication or multi-user access. Do not use sensitive company documents in a shared or public deployment without adding access controls.

## Project structure

```text
backend/
  app/
    answer_service.py        # Local retrieval-grounded answers
    chunking_service.py      # Overlapping text chunks
    config.py                # Local Ollama configuration
    document_service.py      # PDF, DOCX, TXT extraction
    main.py                  # FastAPI routes
    vector_store.py          # Ollama embeddings and Chroma storage
  tests/
frontend/
  app.py                     # Streamlit interface
data/
  chroma/                    # Local vector database, ignored by Git
  uploads/                   # Temporary uploads, ignored by Git
```

## Future improvements

- Authentication and role-based document access
- OCR for scanned PDFs
- Background indexing for large files
- Evaluation datasets and RAG-quality metrics
- Managed vector database for multi-user deployment
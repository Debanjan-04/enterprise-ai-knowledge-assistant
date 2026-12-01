# Enterprise AI Knowledge Assistant

A local Retrieval-Augmented Generation (RAG) application that lets users upload internal PDF, DOCX, and TXT documents, then ask grounded questions with source citations.

Built as a practical AI-engineering portfolio project.

## What it does

- Uploads PDF, DOCX, and TXT files
- Extracts readable text and splits it into overlapping chunks
- Creates OpenAI embeddings for document chunks
- Stores vectors locally with Chroma
- Retrieves the most relevant passages for every question
- Generates an answer grounded only in those passages
- Shows document name, chunk number, and source excerpt
- Uses FastAPI for the backend and Streamlit for the interface
- Keeps secrets in `.env`, never in source code

## Architecture

```mermaid
flowchart LR
    U[User] --> UI[Streamlit UI :8501]
    UI --> API[FastAPI API :8000]

    API --> V[Upload validation]
    V --> E[Text extraction\nPDF / DOCX / TXT]
    E --> C[Chunking]
    C --> O[OpenAI embeddings]
    O --> DB[(Chroma local vector store)]

    API --> Q[Question endpoint]
    Q --> R[Similarity retrieval]
    DB --> R
    R --> L[OpenAI answer generation]
    L --> S[Answer with citations]
    S --> UI
```

## Tech stack

- Python 3.11
- FastAPI
- Streamlit
- OpenAI API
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

### 2. Create and activate a virtual environment

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and add your OpenAI API key:

```dotenv
OPENAI_API_KEY=your_key_here
```

Never commit `.env`.

### 5. Run the application

In the first terminal:

```bash
source .venv/bin/activate
uvicorn backend.app.main:app --reload
```

In a second terminal:

```bash
source .venv/bin/activate
streamlit run frontend/app.py
```

Open <http://localhost:8501>.

FastAPI's interactive API documentation is at <http://localhost:8000/docs>.

## Run with Docker

Make sure Docker Desktop is running and `.env` contains your API key.

```bash
docker compose up --build
```

Open <http://localhost:8501>.

To stop the application:

```bash
docker compose down
```

Chroma data persists in the Docker volume. To remove that local knowledge-base data too:

```bash
docker compose down -v
```

## Run tests

```bash
python -m pytest backend/tests -v
```

## Demo script

1. Start the API and Streamlit UI.
2. Upload a small policy, handbook, or product document.
3. Ask a question whose answer appears in that document.
4. Point out that the response includes:
   - a concise grounded answer;
   - the document name;
   - the chunk number;
   - the retrieved source excerpt.
5. Ask something not covered by the document and show that the assistant says it lacks relevant information instead of inventing an answer.

Example test document:

```text
Acme Corp employees may work remotely up to three days per week with manager approval. Expense reports must be submitted within 30 days of purchase.
```

Example question:

```text
How many remote days may employees work each week?
```

## Security and document handling

- API keys are read from `.env`, which is ignored by Git and Docker builds.
- Uploads are limited to PDF, DOCX, and TXT.
- Files are limited to 10 MB by default.
- Filenames are sanitized before temporary storage.
- Original uploaded files are removed after text extraction.
- Only searchable text chunks are retained in the local Chroma database.
- The MVP does not include authentication or multi-user access. Do not use production-sensitive company documents without adding authentication, authorization, encryption, and an appropriate data-retention policy.

## Project structure

```text
backend/
  app/
    answer_service.py        # Retrieval-grounded answer generation
    chunking_service.py      # Overlapping text chunks
    config.py                # Environment-based configuration
    document_service.py      # PDF, DOCX, TXT extraction
    main.py                  # FastAPI routes
    vector_store.py          # OpenAI embeddings and Chroma storage
  tests/
    test_chunking_service.py
frontend/
  app.py                     # Streamlit interface
data/
  chroma/                    # Local vector database, ignored by Git
  uploads/                   # Temporary uploads, ignored by Git
```

## Future improvements

- Conversation history persisted per user session
- Document list and delete controls in the UI
- Authentication and role-based access control
- Background indexing for large documents
- OCR for scanned PDFs
- Evaluation dataset and answer-quality metrics
- Cloud deployment with managed secrets and persistent storage

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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

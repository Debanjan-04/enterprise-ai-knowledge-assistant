from pathlib import Path

from docx import Document
from pypdf import PdfReader

from backend.app.config import get_settings


class DocumentExtractionError(ValueError):
    """Raised when a document cannot be safely converted to text."""


def extract_text_from_file(file_path: Path) -> str:
    """Extract readable text from a TXT, PDF, or DOCX file."""
    if not file_path.exists() or not file_path.is_file():
        raise DocumentExtractionError("The uploaded file could not be found.")

    suffix = file_path.suffix.lower()
    settings = get_settings()

    if suffix not in settings.allowed_extensions:
        allowed = ", ".join(sorted(settings.allowed_extensions))
        raise DocumentExtractionError(f"Unsupported file type. Allowed types: {allowed}")

    try:
        if suffix == ".txt":
            text = file_path.read_text(encoding="utf-8", errors="replace")
        elif suffix == ".pdf":
            text = _extract_pdf_text(file_path)
        else:
            text = _extract_docx_text(file_path)
    except DocumentExtractionError:
        raise
    except Exception as error:
        raise DocumentExtractionError(
            "The document could not be read. It may be damaged or password-protected."
        ) from error

    cleaned_text = text.strip()
    if not cleaned_text:
        raise DocumentExtractionError(
            "No readable text was found in this document. "
            "Scanned PDFs are not supported in this MVP."
        )

    return cleaned_text


def _extract_pdf_text(file_path: Path) -> str:
    """Extract text from a non-encrypted PDF."""
    reader = PdfReader(str(file_path))

    if reader.is_encrypted:
        raise DocumentExtractionError("Password-protected PDFs are not supported.")

    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _extract_docx_text(file_path: Path) -> str:
    """Extract paragraph text from a DOCX file."""
    document = Document(str(file_path))
    return "\n".join(paragraph.text for paragraph in document.paragraphs)

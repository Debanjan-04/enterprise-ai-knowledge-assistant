import pytest

from backend.app.document_service import (
    DocumentExtractionError,
    extract_text_from_file,
)


def test_extract_text_from_txt_file(tmp_path) -> None:
    document = tmp_path / "handbook.txt"
    document.write_text("Remote work is allowed three days per week.", encoding="utf-8")

    extracted_text = extract_text_from_file(document)

    assert extracted_text == "Remote work is allowed three days per week."


def test_extract_text_rejects_unsupported_file_type(tmp_path) -> None:
    document = tmp_path / "notes.md"
    document.write_text("# Notes", encoding="utf-8")

    with pytest.raises(DocumentExtractionError, match="Unsupported file type"):
        extract_text_from_file(document)


def test_extract_text_rejects_empty_file(tmp_path) -> None:
    document = tmp_path / "empty.txt"
    document.write_text("   ", encoding="utf-8")

    with pytest.raises(DocumentExtractionError, match="No readable text"):
        extract_text_from_file(document)

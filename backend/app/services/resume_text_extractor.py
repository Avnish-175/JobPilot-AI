from pathlib import Path

import docx
import fitz

from app.core.exceptions import AppError


def extract_text_from_file(file_path: Path) -> str:
    """Extract plain text from a PDF or DOCX resume file."""
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        return _extract_pdf(file_path)
    if suffix == ".docx":
        return _extract_docx(file_path)
    raise AppError(f"Unsupported resume file type: {suffix}", status_code=400)


def _extract_pdf(file_path: Path) -> str:
    try:
        chunks = []
        with fitz.open(str(file_path)) as doc:
            for page in doc:
                text = page.get_text("text")
                if text:
                    chunks.append(text)
        return "\n".join(chunks).strip()
    except Exception as exc:
        raise AppError(f"Failed to read PDF file: {exc}", status_code=422) from exc


def _extract_docx(file_path: Path) -> str:
    try:
        document = docx.Document(str(file_path))
        paragraphs = [p.text.strip() for p in document.paragraphs if p.text and p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
                if cells:
                    paragraphs.append(" | ".join(cells))
        return "\n".join(paragraphs).strip()
    except Exception as exc:
        raise AppError(f"Failed to read DOCX file: {exc}", status_code=422) from exc

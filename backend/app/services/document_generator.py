from pathlib import Path
from typing import Any, Dict, List, Tuple
from uuid import uuid4

import docx
import fitz

from app.config import get_settings
from app.core.exceptions import AppError


def generate_resume_document(
    content_json: Dict[str, Any], file_format: str
) -> Tuple[str, Path, int]:
    """Generate an ATS-friendly PDF or DOCX resume in private storage."""
    fmt = file_format.lower()
    if fmt not in ("pdf", "docx"):
        raise AppError("Format must be 'pdf' or 'docx'.", status_code=400)

    settings = get_settings()
    settings.generated_docs_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"resume_{uuid4().hex}.{fmt}"
    destination = (settings.generated_docs_dir / stored_filename).resolve()

    lines = _resume_json_to_lines(content_json)
    if fmt == "docx":
        _write_docx(destination, lines)
    else:
        _write_pdf(destination, lines)

    return stored_filename, destination, destination.stat().st_size


def generate_cover_letter_document(
    text: str, file_format: str
) -> Tuple[str, Path, int]:
    """Generate an ATS-friendly PDF or DOCX cover letter in private storage."""
    fmt = file_format.lower()
    if fmt not in ("pdf", "docx"):
        raise AppError("Format must be 'pdf' or 'docx'.", status_code=400)

    settings = get_settings()
    settings.generated_docs_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"cover_letter_{uuid4().hex}.{fmt}"
    destination = (settings.generated_docs_dir / stored_filename).resolve()

    lines = [line for line in text.splitlines()]
    if fmt == "docx":
        _write_docx(destination, lines)
    else:
        _write_pdf(destination, lines)

    return stored_filename, destination, destination.stat().st_size


def _resume_json_to_lines(content: Dict[str, Any]) -> List[str]:
    lines: List[str] = []
    if content.get("header"):
        lines.append(str(content["header"]))
        lines.append("")
    if content.get("summary"):
        lines.append("SUMMARY")
        lines.append(str(content["summary"]))
        lines.append("")
    if content.get("skills"):
        lines.append("SKILLS")
        lines.append(", ".join(str(s) for s in content["skills"]))
        lines.append("")
    if content.get("education"):
        lines.append("EDUCATION")
        for ed in content["education"]:
            lines.append(str(ed))
        lines.append("")
    if content.get("experience"):
        lines.append("EXPERIENCE")
        for exp in content["experience"]:
            lines.append(str(exp))
        lines.append("")
    if content.get("projects"):
        lines.append("PROJECTS")
        for proj in content["projects"]:
            lines.append(str(proj))
        lines.append("")
    if content.get("certifications"):
        lines.append("CERTIFICATIONS")
        for cert in content["certifications"]:
            lines.append(str(cert))
    return lines


def _write_docx(destination: Path, lines: List[str]) -> None:
    doc = docx.Document()
    for line in lines:
        p = doc.add_paragraph(line)
        p.paragraph_format.space_after = docx.shared.Pt(4)
    doc.save(str(destination))


def _write_pdf(destination: Path, lines: List[str]) -> None:
    doc = fitz.open()
    page = doc.new_page()
    y = 50
    margin_x = 50
    max_width = 495

    for line in lines:
        if y > 770:
            page = doc.new_page()
            y = 50
        rect = fitz.Rect(margin_x, y, margin_x + max_width, y + 60)
        rc = page.insert_textbox(rect, line, fontsize=10.5, fontname="helv")
        used_lines = max(1, len(line) // 85 + 1)
        y += 15 * used_lines if rc >= 0 else 18

    doc.save(str(destination))
    doc.close()

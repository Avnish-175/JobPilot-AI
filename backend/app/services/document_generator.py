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
    """Write wrapped text without silently dropping lines that exceed a PDF text box."""
    doc = fitz.open()
    page = doc.new_page()
    font = fitz.Font("helv")
    font_size = 10.5
    line_height = 15
    margin_x = 50
    max_width = 495
    bottom = 790
    y = 50

    def add_page() -> None:
        nonlocal page, y
        page = doc.new_page()
        y = 50

    for raw_line in lines:
        # The built-in Helvetica font is WinAnsi; normalize common punctuation first.
        line = (
            str(raw_line)
            .replace("\u2014", "-")
            .replace("\u2013", "-")
            .replace("\u2018", "'")
            .replace("\u2019", "'")
            .replace("\u201c", '"')
            .replace("\u201d", '"')
            .replace("\u2022", "-")
        )
        line = line.encode("cp1252", errors="replace").decode("cp1252")

        if not line.strip():
            y += line_height
            if y > bottom:
                add_page()
            continue

        words = line.split()
        wrapped: List[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if font.text_length(candidate, fontsize=font_size) <= max_width:
                current = candidate
                continue

            if current:
                wrapped.append(current)
                current = ""

            # Keep even unusually long unbroken tokens inside the printable width.
            if font.text_length(word, fontsize=font_size) <= max_width:
                current = word
            else:
                fragment = ""
                for character in word:
                    if font.text_length(fragment + character, fontsize=font_size) > max_width and fragment:
                        wrapped.append(fragment)
                        fragment = character
                    else:
                        fragment += character
                current = fragment

        if current:
            wrapped.append(current)

        for wrapped_line in wrapped:
            if y > bottom:
                add_page()
            page.insert_text(
                (margin_x, y),
                wrapped_line,
                fontsize=font_size,
                fontname="helv",
            )
            y += line_height

    doc.save(str(destination))
    doc.close()

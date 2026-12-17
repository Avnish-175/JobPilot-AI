import json
import re
from typing import Any, Dict, List, Tuple

import httpx

from app.config import get_settings

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4}")
URL_RE = re.compile(r"https?://[^\s,;|<>()]+", re.IGNORECASE)
YEAR_RE = re.compile(r"\b(19\d{2}|20[0-3]\d)\b")
CGPA_RE = re.compile(r"(?:CGPA|GPA)\s*[:\-]?\s*(\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)?)", re.IGNORECASE)
PERCENT_RE = re.compile(r"\b(\d{2}(?:\.\d+)?\s*%)\b")

SECTION_ALIASES = {
    "education": ("education", "academic", "academics", "qualification", "qualifications"),
    "skills": ("skills", "technical skills", "technologies", "tech stack", "core competencies"),
    "projects": ("projects", "personal projects", "academic projects", "key projects"),
    "experience": ("experience", "work experience", "internship", "internships", "employment"),
    "certifications": ("certifications", "certificates", "licenses", "courses"),
}

SKILL_CATALOG: Dict[str, Tuple[str, ...]] = {
    "Programming languages": (
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C", "Go", "Rust", "SQL", "Bash",
    ),
    "Backend technologies": (
        "FastAPI", "Django", "Flask", "Spring Boot", "Spring", "Node.js", "Express", "REST API", "GraphQL",
    ),
    "Frontend technologies": (
        "React", "Next.js", "Vue", "Tailwind CSS", "HTML", "CSS", "Vite", "Redux",
    ),
    "Databases": (
        "PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis", "Oracle", "SQLAlchemy",
    ),
    "AI and machine learning": (
        "Scikit-learn", "Machine Learning", "XGBoost", "LightGBM", "Pandas", "NumPy", "Matplotlib",
    ),
    "Deep learning": (
        "PyTorch", "TensorFlow", "Keras", "CNN", "RNN", "Transformers",
    ),
    "NLP and GenAI": (
        "NLP", "GenAI", "LLM", "LangChain", "LlamaIndex", "Ollama", "RAG", "Sentence Transformers", "Hugging Face",
    ),
    "Developer tools": (
        "Git", "GitHub", "Docker", "Linux", "VS Code", "Postman", "Pytest", "Alembic", "Playwright",
    ),
    "Other technical skills": (
        "Data Structures", "Algorithms", "OOP", "System Design", "CI/CD",
    ),
}


def parse_resume_text(raw_text: str) -> Tuple[Dict[str, Any], List[str], bool]:
    """Parse resume text into structured, unverified candidate data.

    Returns (parsed_data, warnings, needs_review).
    """
    warnings: List[str] = []
    if not raw_text or len(raw_text.strip()) < 20:
        warnings.append("Extracted text is very short or empty; manual entry is recommended.")
        return (
            {
                "personal": {},
                "education": [],
                "skills": [],
                "projects": [],
                "experience": [],
                "certifications": [],
            },
            warnings,
            True,
        )

    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    personal = _extract_personal_info(raw_text, lines, warnings)
    sections = _split_sections(lines)

    education = _extract_education(sections.get("education", []))
    skills = _extract_skills(raw_text)
    projects = _extract_projects(sections.get("projects", []))
    experience = _extract_experience(sections.get("experience", []))
    certifications = _extract_certifications(sections.get("certifications", []))

    if not education:
        warnings.append("No education section clearly detected; please verify.")
    if not skills:
        warnings.append("No known technical skills matched; please add skills manually.")

    parsed_data: Dict[str, Any] = {
        "personal": personal,
        "education": education,
        "skills": skills,
        "projects": projects,
        "experience": experience,
        "certifications": certifications,
    }

    ollama_note = _try_ollama_summary(raw_text)
    if ollama_note:
        parsed_data["ollama_notes"] = ollama_note

    # Always require candidate review before treating extracted data as verified
    return parsed_data, warnings, True


def _extract_personal_info(
    raw_text: str, lines: List[str], warnings: List[str]
) -> Dict[str, Any]:
    emails = EMAIL_RE.findall(raw_text)
    phones = PHONE_RE.findall(raw_text)
    urls = URL_RE.findall(raw_text)

    linkedin_url = next((u for u in urls if "linkedin.com" in u.lower()), None)
    github_url = next((u for u in urls if "github.com" in u.lower()), None)
    portfolio_url = next(
        (
            u
            for u in urls
            if "linkedin.com" not in u.lower() and "github.com" not in u.lower()
        ),
        None,
    )

    full_name = ""
    if lines:
        first_line = lines[0]
        if not EMAIL_RE.search(first_line) and not URL_RE.search(first_line) and len(first_line.split()) <= 5:
            full_name = first_line
        else:
            warnings.append("Could not confidently detect full name from header.")

    return {
        "full_name": full_name,
        "email": emails[0] if emails else None,
        "phone": phones[0].strip() if phones else None,
        "linkedin_url": linkedin_url,
        "github_url": github_url,
        "portfolio_url": portfolio_url,
    }


def _split_sections(lines: List[str]) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {}
    current_section = "header"
    sections[current_section] = []

    for line in lines:
        normalized = re.sub(r"[:\-_]+$", "", line.strip().lower())
        matched_section = None
        if len(normalized.split()) <= 4:
            for section_key, aliases in SECTION_ALIASES.items():
                if normalized in aliases:
                    matched_section = section_key
                    break
        if matched_section:
            current_section = matched_section
            sections.setdefault(current_section, [])
        else:
            sections.setdefault(current_section, []).append(line)

    return sections


def _extract_skills(raw_text: str) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = []
    seen = set()
    for category, keywords in SKILL_CATALOG.items():
        for skill in keywords:
            pattern = re.compile(rf"(?<!\w){re.escape(skill)}(?!\w)", re.IGNORECASE)
            if pattern.search(raw_text) and skill.lower() not in seen:
                seen.add(skill.lower())
                found.append(
                    {
                        "name": skill,
                        "category": category,
                        "proficiency_level": None,
                        "years_of_experience": None,
                    }
                )
    return found


def _extract_education(lines: List[str]) -> List[Dict[str, Any]]:
    if not lines:
        return []
    block = " | ".join(lines[:6])
    years = [int(y) for y in YEAR_RE.findall(block)]
    cgpa_match = CGPA_RE.search(block)
    percent_match = PERCENT_RE.search(block)
    grade = cgpa_match.group(1) if cgpa_match else (percent_match.group(1) if percent_match else None)

    return [
        {
            "institution": lines[0][:255],
            "degree": lines[1][:255] if len(lines) > 1 else "",
            "branch": None,
            "start_year": years[0] if len(years) >= 2 else None,
            "graduation_year": years[-1] if years else None,
            "grade": grade,
            "coursework": [],
            "needs_review": True,
        }
    ]


def _extract_projects(lines: List[str]) -> List[Dict[str, Any]]:
    if not lines:
        return []
    projects: List[Dict[str, Any]] = []
    for line in lines[:5]:
        if len(line) < 4:
            continue
        urls = URL_RE.findall(line)
        github_url = next((u for u in urls if "github.com" in u.lower()), None)
        projects.append(
            {
                "name": line.split("|")[0].split("—")[0].strip()[:255],
                "description": line,
                "technologies": [],
                "project_url": None,
                "github_url": github_url,
                "contributions": [],
                "achievements": [],
                "needs_review": True,
            }
        )
    return projects


def _extract_experience(lines: List[str]) -> List[Dict[str, Any]]:
    if not lines:
        return []
    return [
        {
            "organization": lines[0][:255],
            "job_title": lines[1][:255] if len(lines) > 1 else "",
            "employment_type": None,
            "start_date": None,
            "end_date": None,
            "description": "\n".join(lines[:4]),
            "technologies": [],
            "needs_review": True,
        }
    ]


def _extract_certifications(lines: List[str]) -> List[Dict[str, Any]]:
    certs: List[Dict[str, Any]] = []
    for line in lines[:5]:
        if len(line) < 4:
            continue
        urls = URL_RE.findall(line)
        certs.append(
            {
                "name": line[:255],
                "issuing_organization": None,
                "issue_date": None,
                "credential_url": urls[0] if urls else None,
                "needs_review": True,
            }
        )
    return certs


def _try_ollama_summary(raw_text: str) -> str | None:
    """Optional local Ollama check; never required and never downloads models."""
    settings = get_settings()
    try:
        response = httpx.post(
            f"{settings.ollama_base_url}/api/generate",
            json={
                "model": settings.ollama_model,
                "prompt": (
                    "List any ambiguous sections in this resume in 2 short bullet points. "
                    "Do not invent any facts:\n\n" + raw_text[:2500]
                ),
                "stream": False,
            },
            timeout=5.0,
        )
        if response.status_code == 200:
            data = response.json()
            text = data.get("response")
            if isinstance(text, str) and text.strip():
                return text.strip()
    except Exception:
        return None
    return None

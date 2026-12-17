from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import get_settings

_EMBEDDING_MODEL = None
_EMBEDDING_MODEL_CHECKED = False


def _get_local_sentence_transformer():
    """Load all-MiniLM-L6-v2 only if already cached locally; never auto-download."""
    global _EMBEDDING_MODEL, _EMBEDDING_MODEL_CHECKED
    if _EMBEDDING_MODEL_CHECKED:
        return _EMBEDDING_MODEL
    _EMBEDDING_MODEL_CHECKED = True
    try:
        from sentence_transformers import SentenceTransformer

        settings = get_settings()
        _EMBEDDING_MODEL = SentenceTransformer(
            settings.embedding_model_name, local_files_only=True
        )
    except Exception:
        _EMBEDDING_MODEL = None
    return _EMBEDDING_MODEL


def compute_text_similarity(text_a: str, text_b: str) -> Tuple[float, str]:
    """Return (similarity_0_to_1, method_name) using local SentenceTransformer or TF-IDF."""
    if not text_a.strip() or not text_b.strip():
        return 0.0, "rule_based_only"

    model = _get_local_sentence_transformer()
    if model is not None:
        try:
            embeddings = model.encode([text_a[:2000], text_b[:2000]], normalize_embeddings=True)
            score = float(embeddings[0] @ embeddings[1])
            return max(0.0, min(1.0, score)), "sentence_transformers+rules"
        except Exception:
            pass

    try:
        vectorizer = TfidfVectorizer(stop_words="english", max_features=1500)
        matrix = vectorizer.fit_transform([text_a[:3000], text_b[:3000]])
        sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        return max(0.0, min(1.0, sim)), "tfidf_cosine+rules"
    except Exception:
        return 0.0, "rule_based_only"


@dataclass
class MatchEvaluation:
    overall_score: float
    score_breakdown: Dict[str, float]
    matched_skills: List[str]
    missing_skills: List[str]
    additional_preferred_skills: List[str]
    relevant_projects: List[str]
    relevant_experience: List[str]
    matching_explanation: str
    matching_method: str


def evaluate_match(
    *,
    candidate_profile: Any,
    verified_skills: List[str],
    educations: List[Any],
    projects: List[Any],
    experiences: List[Any],
    job: Any,
) -> MatchEvaluation:
    """Compute explainable weighted match score (0-100) for a candidate and job."""
    settings = get_settings()

    cand_skills_lower = {s.strip().lower(): s.strip() for s in verified_skills if s.strip()}
    job_req_skills = list(dict.fromkeys(job.required_skills or []))
    job_pref_skills = list(dict.fromkeys(job.preferred_skills or []))

    matched_skills: List[str] = []
    missing_skills: List[str] = []
    for req in job_req_skills:
        if req.lower() in cand_skills_lower:
            matched_skills.append(req)
        else:
            missing_skills.append(req)

    additional_preferred = [
        p for p in job_pref_skills if p.lower() in cand_skills_lower
    ]

    # 1. Skills score (0-1)
    if job_req_skills:
        skills_ratio = len(matched_skills) / len(job_req_skills)
    else:
        skills_ratio = 0.5 if cand_skills_lower else 0.0

    # 2. Role/title relevance (0-1) using semantic/TF-IDF + target_roles overlap
    target_roles_text = " ".join(candidate_profile.target_roles or [])
    candidate_summary = f"{target_roles_text} {' '.join(verified_skills)}"
    job_summary = f"{job.title} {job.description or ''}"
    sim_score, method_used = compute_text_similarity(candidate_summary, job_summary)
    title_lower = (job.title or "").lower()
    direct_role_hit = any(
        r.lower() in title_lower for r in (candidate_profile.target_roles or []) if r
    )
    role_ratio = min(1.0, (0.65 * sim_score) + (0.35 if direct_role_hit else 0.0))

    # 3. Education relevance (0-1)
    edu_text = " ".join(
        f"{e.degree} {e.branch or ''}" for e in educations if getattr(e, "is_verified", False)
    ) or (candidate_profile.education or "")
    # Education is neutral when the listing has no explicit education requirement.
    education_requirement = (job.eligibility_info or "") + " " + (job.description or "")
    degree_terms = ("bachelor", "b.tech", "btech", "b.e.", "be ", "master", "m.tech", "mtech", "mba", "computer science", "engineering")
    stated_education = any(term in education_requirement.lower() for term in degree_terms)
    if not stated_education:
        edu_ratio = 0.5
    elif edu_text.strip():
        candidate_edu = edu_text.lower()
        edu_ratio = 1.0 if any(term in candidate_edu for term in degree_terms if term in education_requirement.lower()) else 0.0
    else:
        edu_ratio = 0.0

    # 4. Experience relevance (0-1)
    relevant_exp: List[str] = []
    for exp in experiences:
        exp_text = f"{exp.job_title} {exp.organization} {exp.description or ''}".lower()
        if any(s.lower() in exp_text for s in job_req_skills) or any(
            w in exp_text for w in title_lower.split() if len(w) > 3
        ):
            relevant_exp.append(f"{exp.job_title} at {exp.organization}")

    is_fresher_job = (job.experience_level or "").lower().startswith("fresher")
    if relevant_exp:
        exp_ratio = 1.0
    elif is_fresher_job or experiences:
        exp_ratio = 0.75
    else:
        exp_ratio = 0.4

    # Relevant projects
    relevant_projects: List[str] = []
    for proj in projects:
        proj_text = f"{proj.name} {proj.description or ''} {' '.join(proj.technologies or [])}".lower()
        if any(s.lower() in proj_text for s in job_req_skills) or any(
            w in proj_text for w in title_lower.split() if len(w) > 3
        ):
            relevant_projects.append(proj.name)

    # 5. Location & work-mode preference (0-1)
    pref_loc = (candidate_profile.preferred_location or "").lower()
    job_loc = (job.location or "").lower()
    work_mode = (job.work_mode or "").lower()
    if "anywhere" in pref_loc or "india" in pref_loc and "india" in job_loc or work_mode == "remote":
        loc_ratio = 1.0
    elif pref_loc and job_loc and pref_loc in job_loc:
        loc_ratio = 1.0
    elif not job_loc:
        loc_ratio = 0.6
    else:
        loc_ratio = 0.3

    # 6. Employment preference (0-1)
    pref_emp = [e.lower() for e in (candidate_profile.employment_types or [])]
    job_emp = (job.employment_type or "").lower()
    if not job_emp or not pref_emp:
        emp_ratio = 0.7
    elif any(e in job_emp or job_emp in e for e in pref_emp):
        emp_ratio = 1.0
    else:
        emp_ratio = 0.2

    breakdown = {
        "skills": round(skills_ratio * 100, 1),
        "role": round(role_ratio * 100, 1),
        "education": round(edu_ratio * 100, 1),
        "experience": round(exp_ratio * 100, 1),
        "location": round(loc_ratio * 100, 1),
        "employment": round(emp_ratio * 100, 1),
    }

    overall = (
        skills_ratio * settings.match_weight_skills
        + role_ratio * settings.match_weight_role
        + edu_ratio * settings.match_weight_education
        + exp_ratio * settings.match_weight_experience
        + loc_ratio * settings.match_weight_location
        + emp_ratio * settings.match_weight_employment
    ) * 100.0

    explanation_parts = [
        f"Matched {len(matched_skills)}/{len(job_req_skills)} required skills."
        if job_req_skills
        else "No explicit required skills listed; scored on profile relevance.",
        f"Role alignment: {breakdown['role']}%.",
    ]
    if relevant_projects:
        explanation_parts.append(f"Relevant projects: {', '.join(relevant_projects[:3])}.")

    return MatchEvaluation(
        overall_score=round(max(0.0, min(100.0, overall)), 1),
        score_breakdown=breakdown,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        additional_preferred_skills=additional_preferred,
        relevant_projects=relevant_projects,
        relevant_experience=relevant_exp,
        matching_explanation=" ".join(explanation_parts),
        matching_method=method_used,
    )

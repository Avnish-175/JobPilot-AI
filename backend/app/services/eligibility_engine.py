import re
from dataclasses import dataclass
from typing import Any, Dict, List

BATCH_RE = re.compile(r"\b(202[4-9]|2030)\s*(?:batch|grad|graduate|passout)\b", re.IGNORECASE)
EXPERIENCE_YEARS_RE = re.compile(r"\b(\d+)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?experience\b", re.IGNORECASE)


@dataclass
class EligibilityResult:
    status: str  # Eligible | Potentially Eligible | Not Eligible | Unknown / Insufficient Information
    reasons: List[Dict[str, str]]


def evaluate_eligibility(
    *,
    candidate_profile: Any,
    educations: List[Any],
    experiences: List[Any],
    job: Any,
) -> EligibilityResult:
    """Evaluate candidate eligibility strictly from explicit job requirements."""
    reasons: List[Dict[str, str]] = []
    text = f"{job.title or ''}\n{job.eligibility_info or ''}\n{job.description or ''}"

    has_hard_mismatch = False
    has_uncertainty = False

    # 1. Graduation batch check (only if explicitly stated)
    batch_match = BATCH_RE.search(text)
    if batch_match:
        required_batch = int(batch_match.group(1))
        cand_year = candidate_profile.graduation_year
        if cand_year == required_batch:
            reasons.append({
                "criterion": "Graduation Batch",
                "status": "met",
                "detail": f"Job mentions {required_batch} batch; candidate graduates in {cand_year}.",
            })
        else:
            has_hard_mismatch = True
            reasons.append({
                "criterion": "Graduation Batch",
                "status": "not_met",
                "detail": f"Job specifies {required_batch} batch; candidate graduates in {cand_year}.",
            })

    # 2. Experience years check (only if explicitly stated)
    exp_match = EXPERIENCE_YEARS_RE.search(text)
    if exp_match:
        req_years = int(exp_match.group(1))
        is_fresher = (candidate_profile.experience_level or "").lower() == "fresher"
        if req_years >= 2 and is_fresher and len(experiences) == 0:
            has_hard_mismatch = True
            reasons.append({
                "criterion": "Experience",
                "status": "not_met",
                "detail": f"Job requires {req_years}+ years of experience; candidate is Fresher.",
            })
        elif req_years >= 1 and is_fresher and len(experiences) == 0:
            has_hard_mismatch = True
            reasons.append({
                "criterion": "Experience",
                "status": "not_met",
                "detail": f"Job explicitly requires {req_years}+ year(s) of experience; no experience is recorded for this fresher profile.",
            })
        else:
            has_uncertainty = True
            reasons.append({
                "criterion": "Experience",
                "status": "uncertain",
                "detail": f"Job mentions {req_years}+ years; verify against your {len(experiences)} experience record(s).",
            })

    # 3. Education: do not claim a requirement is met unless the listing states one.
    education_text = f"{job.eligibility_info or ''} {job.description or ''}".lower()
    degree_terms = ("bachelor", "b.tech", "btech", "b.e.", "master", "m.tech", "mtech", "mba", "computer science", "engineering")
    stated_degree_terms = [term for term in degree_terms if term in education_text]
    candidate_education_text = " ".join(
        f"{e.degree} {e.branch or ''}" for e in educations if getattr(e, "is_verified", False)
    ).lower() or (candidate_profile.education or "").lower()
    if stated_degree_terms:
        if candidate_education_text and any(term in candidate_education_text for term in stated_degree_terms):
            reasons.append({
                "criterion": "Education",
                "status": "met",
                "detail": f"Candidate education appears consistent with the stated requirement ({', '.join(stated_degree_terms)}).",
            })
        elif candidate_education_text:
            has_hard_mismatch = True
            reasons.append({
                "criterion": "Education",
                "status": "not_met",
                "detail": "The stated education requirement could not be matched to the recorded candidate qualification; review manually.",
            })
        else:
            has_uncertainty = True
            reasons.append({
                "criterion": "Education",
                "status": "unknown",
                "detail": "The listing states an education requirement, but candidate education details are incomplete.",
            })
    elif not candidate_education_text:
        has_uncertainty = True
        reasons.append({
            "criterion": "Education",
            "status": "unknown",
            "detail": "Candidate education details are incomplete.",
        })

    if has_hard_mismatch:
        status = "Not Eligible"
    elif not batch_match and not exp_match:
        status = "Unknown / Insufficient Information"
        reasons.append({
            "criterion": "Explicit Requirements",
            "status": "unknown",
            "detail": "Job listing does not state explicit batch, CGPA, or experience cutoffs.",
        })
    elif has_uncertainty:
        status = "Potentially Eligible"
    else:
        status = "Eligible"

    return EligibilityResult(status=status, reasons=reasons)

# JobPilot AI — Architecture Overview

## 1. Local-First & Security Principles

- **Localhost binding:** FastAPI binds to `127.0.0.1:8000` and Vite binds to `127.0.0.1:5173` by default.
- **Private storage:** Resumes, generated documents, application proofs, and logs live in `storage/`, outside any publicly served directory, and are excluded from Git via `.gitignore`.
- **No paid AI APIs:** Designed around local Ollama inference, Sentence Transformers, and Scikit-learn.
- **Compliance-first sourcing:** Job-source adapters are designed to respect platform terms, API permissions, and access restrictions. No CAPTCHA, MFA, or anti-automation bypasses.

## 2. Database Architecture

### Implemented
- `candidate_profiles`, resumes, structured candidate education/skills/projects/experience/certifications.
- `jobs`, `job_searches`, and `saved_jobs` for normalized opportunities and bookmarks.

### Implemented in Phase 4
- `tailored_resumes`, `cover_letters`, and `generated_documents` for job-specific preparation and private exports.

### Implemented in Phase 5
- `referral_contacts` and `referral_outreaches` for public contact evidence, verification state, and manually tracked outreach.

### Planned for Upcoming Phases
- **Applications:** `applications`, `application_events`
- **System & Automation:** `automation_runs`, `notifications`, `user_settings`, `audit_events`

## 3. Job-Source Adapter Architecture (Phase 2)

`backend/app/integrations/base.py` defines `JobSourceAdapter` and `NormalizedJob`.
- **Active ATS Adapters (`backend/app/integrations/ats_adapters.py`):** Greenhouse, Lever, Ashby, and SmartRecruiters using their public job-board endpoints, configured via `backend/app/integrations/boards_config.py`.
- **Manual Link / Limited Sources:** LinkedIn, Indeed, Naukri, Glassdoor, Internshala, Wellfound, YC Work at a Startup, Company Career Pages, and RSS Feeds are tracked honestly in `registry.py` without unauthorized scraping.
- **Deduplication & Refresh:** `JobDiscoveryService` deduplicates by `(source_name, external_source_id)` and `normalized_apply_url`, updating `last_verified_at` on refresh.

## 4. AI Matching & Eligibility Engine (Phase 3)

- **Matching (`backend/app/services/matching_engine.py`):** Weighted scoring (Skills 35%, Role 25%, Education 15%, Experience 10%, Location 10%, Employment 5%) using local `all-MiniLM-L6-v2` (if cached) or `TfidfVectorizer` + cosine similarity fallback.
- **Eligibility (`backend/app/services/eligibility_engine.py`):** Separate rule-based evaluation against explicit job requirements (`Eligible`, `Potentially Eligible`, `Not Eligible`, `Unknown / Insufficient Information`). Missing requirements never cause automatic rejection.

## 5. Resume Tailoring & Document Generation (Phase 4)

- **Tailoring (`backend/app/services/preparation_service.py`):** Creates job-specific `TailoredResume` and `CoverLetter` versions from verified candidate data without modifying original uploaded resumes.
- **Private Export (`backend/app/services/document_generator.py`):** Generates ATS-friendly PDF (PyMuPDF) and DOCX (python-docx) files in `storage/generated_documents/`, served through `/api/v1/preparation/documents/{id}/download` with candidate-ownership and storage-path validation.


## 6. Referral Intelligence (Phase 5)

- Public-page discovery accepts user-supplied company pages, rejects local/private destinations, does not follow redirects, and limits fetched HTML to 2 MB.
- Discovered profile links remain unverified until explicitly verified. Email outreach requires a verified contact with a valid email address.
- Outreach messages are editable drafts; sending remains a manual user action.

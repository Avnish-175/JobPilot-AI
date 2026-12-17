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

### Implemented in Phase 6
- `applications`, `application_fields`, `automation_runs`, and `application_proofs` track preparation and inspection metadata.
- Playwright inspects public HTTP(S) application pages and pauses on detected CAPTCHA, MFA, or login gates.
- Candidate field suggestions are editable, but JobPilot does not currently fill or submit forms. Submission attempts recorded in the UI are candidate-reported and remain **Unconfirmed**; a user-entered reference is not independent proof.
- URL validation rejects non-public destinations and rechecks browser requests. DNS rebinding remains a residual risk of browser-based URL inspection.

### Planned for Upcoming Phases
- **System:** notifications, user_settings, audit_events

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


## 7. Application Form Inspection (Phase 6)

- Applications are unique per candidate/job. Selected tailored resumes and cover letters must belong to the active candidate and selected job.
- Playwright is limited to public HTTP(S) destinations, rejects private/non-global addresses and unusual ports, and rechecks navigations and subresource requests.
- Inspection only detects standard form controls and suggests values from candidate profile fields. It does not attach documents, populate the browser form, or click a website's submit button.
- CAPTCHA, MFA, login gates, and unsafe navigation pause inspection. Candidates must complete the actual application manually on the original site.
- The API's manual submission record remains `unconfirmed`; no user-supplied reference is treated as independently verified proof.


## 7. Application Form Inspection (Phase 6)

- Applications are unique per candidate/job. Selected tailored resumes and cover letters must belong to the active candidate and selected job.
- Playwright is limited to public HTTP(S) destinations, rejects private/non-global addresses and unusual ports, and rechecks navigations and subresource requests.
- Inspection detects standard form controls and suggests values from candidate profile fields. It does not attach documents, populate the browser form, or click the website's submit button.
- CAPTCHA, MFA, login gates, and unsafe navigation pause inspection. Candidates complete the actual application manually on the original site.
- The manual submission record remains `unconfirmed`; a user-entered reference is not independently verified proof.

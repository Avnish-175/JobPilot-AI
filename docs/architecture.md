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
- Controlled filling attaches private generated documents and pauses for candidate review; JobPilot does not click final submission.
- URL validation rejects non-public destinations and rechecks browser requests. DNS rebinding remains a residual risk.

### Implemented in Phase 7
- `application_events` and `application_notes` provide chronological activity and candidate-owned notes. Applications include follow-up, recruiter, and interview metadata.
- Status changes are validated and recorded with source and timestamp. Legacy statuses are normalized for tracker display; candidate-reported submissions remain unconfirmed without independent confirmation.
- Evidence uploads use randomized private filenames, size/extension/signature checks, candidate ownership, and path-contained downloads.
- `/tracker` provides status, timeline, notes, follow-ups, and evidence management.

### Implemented in Phase 8
- `notifications` stores candidate-owned local notifications with a unique candidate/deduplication-key constraint and optional related job/application references.
- `notification_preferences` stores alert toggles, match threshold, reminder lead time, timezone, and a discovery-frequency value.
- Notification generation covers high-match jobs, application status events, follow-ups, and interviews. No external email/SMS delivery is configured.
- APScheduler runs in-process from the FastAPI startup/shutdown lifecycle. It runs at startup and every six hours while the API process is running. Use a single Uvicorn worker; each worker would otherwise start its own scheduler.
- Analytics use SQL aggregation for discovered jobs, saved jobs, match scores/eligibility, application statuses, and follow-ups.
- Job discovery is still user-triggered; the stored discovery-frequency preference is not yet wired to scheduled discovery.

## 3. Job-Source Adapter Architecture (Phase 2)

`backend/app/integrations/base.py` defines `JobSourceAdapter` and `NormalizedJob`.
- **Active ATS Adapters:** Greenhouse, Lever, Ashby, and SmartRecruiters using public job-board endpoints configured in `boards_config.py`.
- **Manual Link / Limited Sources:** LinkedIn, Indeed, Naukri, Glassdoor, Internshala, Wellfound, YC Work at a Startup, Company Career Pages, and RSS Feeds are tracked without unauthorized scraping.
- **Deduplication & Refresh:** Job discovery deduplicates normalized jobs and refreshes existing records.

## 4. AI Matching & Eligibility Engine (Phase 3)

- Weighted scoring (Skills 35%, Role 25%, Education 15%, Experience 10%, Location 10%, Employment 5%) uses cached local `all-MiniLM-L6-v2` or a TF-IDF/cosine fallback.
- Eligibility is evaluated separately against explicit job requirements. Missing requirements do not cause automatic rejection.

## 5. Resume Tailoring & Document Generation (Phase 4)

- Tailored resumes and cover letters use verified candidate profile facts without modifying original uploaded resumes.
- PDF and DOCX exports are stored privately and served only after candidate ownership and path validation.

## 6. Referral Intelligence (Phase 5)

- Public-page discovery accepts user-supplied company pages, rejects local/private destinations, does not follow redirects, and limits fetched HTML.
- Discovered profile links remain unverified until explicitly verified. Email outreach requires a verified contact with a valid email address.
- Outreach messages are editable drafts; sending remains a manual user action.

## 7. Controlled Application Form Preparation (Phase 6B)

- Playwright fills supported public form controls using reviewed candidate values. A visible browser remains open for candidate review; the final submit action remains manual.
- Browser requests are checked for public destinations. CAPTCHA, MFA, login gates, and unsafe navigation pause the run.
- Generated attachments must belong to the active candidate and job and reside inside private generated-document storage.

# JobPilot AI — Architecture Overview

## 1. Local-First & Security Principles

- **Localhost binding:** FastAPI binds to `127.0.0.1:8000` and Vite binds to `127.0.0.1:5173` by default.
- **Private storage:** Resumes, generated documents, application proofs, and logs live in `storage/`, outside any publicly served directory, and are excluded from Git via `.gitignore`.
- **No paid AI APIs:** Designed around local Ollama inference, Sentence Transformers, and Scikit-learn.
- **Compliance-first sourcing:** Job-source adapters are designed to respect platform terms, API permissions, and access restrictions. No CAPTCHA, MFA, or anti-automation bypasses.

## 2. Database Architecture (Planned & Initial)

### Implemented in Phase 0
- `candidate_profiles`: Stores editable candidate preferences (education, graduation year, experience level, target roles, employment types, location, expected salary, joining timeline).

### Planned for Upcoming Phases
- **Candidate & Resume:** `education`, `skills`, `projects`, `experience`, `resumes`
- **Job Discovery:** `companies`, `job_sources`, `jobs`, `job_skills`
- **Matching & Eligibility:** `job_matches`, `eligibility_checks`
- **Applications & Docs:** `applications`, `application_documents`, `application_events`
- **Referrals:** `referral_contacts`, `referral_outreach`
- **System & Automation:** `automation_runs`, `notifications`, `user_settings`, `audit_events`

## 3. Job-Source Adapter Architecture

`backend/app/integrations/base.py` defines `JobSourceAdapter` (abstract base class) and `NormalizedJob` (standard dataclass). `registry.py` registers supported source keys (`greenhouse`, `lever`, `ashby`, `smartrecruiters`, `linkedin`, `indeed`, `naukri`, `glassdoor`, `internshala`, `wellfound`, `yc_work_at_a_startup`, `company_career_page`, `rss_feed`) for future phases.

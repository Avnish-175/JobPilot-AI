from typing import List

from sqlalchemy.orm import Session

from app.models.candidate_details import (
    CandidateCertification,
    CandidateEducation,
    CandidateExperience,
    CandidateProject,
    CandidateSkill,
)
from app.models.candidate_profile import CandidateProfile
from app.repositories.candidate_details_repo import CandidateDetailsRepository
from app.repositories.candidate_profile_repo import CandidateProfileRepository
from app.repositories.resume_repo import ResumeRepository
from app.schemas.candidate_profile import (
    CandidateProfileUpdate,
    CertificationItem,
    EducationItem,
    ExperienceItem,
    ProfileSummaryResponse,
    ProjectItem,
    SkillItem,
)

DEFAULT_PROFILE_SEED = {
    "full_name": "",
    "education": "B.Tech Computer Science and Engineering",
    "graduation_year": 2027,
    "experience_level": "Fresher",
    "target_roles": [
        "AI Engineer",
        "GenAI Engineer",
        "Machine Learning Engineer",
        "Java Backend Developer",
        "Software Development Engineer",
    ],
    "employment_types": ["Full-time", "Internship"],
    "preferred_location": "Anywhere in India",
    "expected_salary": "₹4–6 LPA",
    "joining_timeline": "After graduation in 2027",
}

NON_NULLABLE_PROFILE_FIELDS = {
    "full_name",
    "education",
    "graduation_year",
    "experience_level",
    "target_roles",
    "employment_types",
    "preferred_location",
    "expected_salary",
    "joining_timeline",
}


class CandidateProfileService:
    """Business logic for reading and updating the candidate profile and details."""

    def __init__(self, db: Session):
        self.db = db
        self.repo = CandidateProfileRepository(db)
        self.details_repo = CandidateDetailsRepository(db)
        self.resume_repo = ResumeRepository(db)

    def get_or_create_profile(self) -> CandidateProfile:
        profile = self.repo.get_primary()
        if profile is None:
            profile = CandidateProfile(**DEFAULT_PROFILE_SEED)
            profile = self.repo.create(profile)
        return profile

    def update_profile(self, payload: CandidateProfileUpdate) -> CandidateProfile:
        profile = self.get_or_create_profile()
        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            if field in NON_NULLABLE_PROFILE_FIELDS and value is None:
                continue
            setattr(profile, field, value)
        return self.repo.save(profile)

    def list_education(self) -> List[CandidateEducation]:
        profile = self.get_or_create_profile()
        return self.details_repo.list_items(CandidateEducation, profile.id)

    def replace_education(
        self, items: List[EducationItem]
    ) -> List[CandidateEducation]:
        profile = self.get_or_create_profile()
        models = [
            CandidateEducation(
                candidate_id=profile.id,
                institution=item.institution,
                degree=item.degree,
                branch=item.branch,
                start_year=item.start_year,
                graduation_year=item.graduation_year,
                grade=item.grade,
                coursework=item.coursework,
                is_verified=item.is_verified,
            )
            for item in items
        ]
        return self.details_repo.replace_items(CandidateEducation, profile.id, models)

    def list_skills(self) -> List[CandidateSkill]:
        profile = self.get_or_create_profile()
        return self.details_repo.list_items(CandidateSkill, profile.id)

    def replace_skills(self, items: List[SkillItem]) -> List[CandidateSkill]:
        profile = self.get_or_create_profile()
        seen = set()
        models: List[CandidateSkill] = []
        for item in items:
            key = item.name.strip().lower()
            if not key or key in seen:
                continue
            seen.add(key)
            models.append(
                CandidateSkill(
                    candidate_id=profile.id,
                    name=item.name.strip(),
                    category=item.category,
                    proficiency_level=item.proficiency_level,
                    years_of_experience=item.years_of_experience,
                    is_verified=item.is_verified,
                )
            )
        return self.details_repo.replace_items(CandidateSkill, profile.id, models)

    def list_projects(self) -> List[CandidateProject]:
        profile = self.get_or_create_profile()
        return self.details_repo.list_items(CandidateProject, profile.id)

    def replace_projects(self, items: List[ProjectItem]) -> List[CandidateProject]:
        profile = self.get_or_create_profile()
        models = [
            CandidateProject(
                candidate_id=profile.id,
                name=item.name,
                description=item.description,
                technologies=item.technologies,
                project_url=item.project_url,
                github_url=item.github_url,
                contributions=item.contributions,
                achievements=item.achievements,
                is_verified=item.is_verified,
            )
            for item in items
        ]
        return self.details_repo.replace_items(CandidateProject, profile.id, models)

    def list_experience(self) -> List[CandidateExperience]:
        profile = self.get_or_create_profile()
        return self.details_repo.list_items(CandidateExperience, profile.id)

    def replace_experience(
        self, items: List[ExperienceItem]
    ) -> List[CandidateExperience]:
        profile = self.get_or_create_profile()
        models = [
            CandidateExperience(
                candidate_id=profile.id,
                organization=item.organization,
                job_title=item.job_title,
                employment_type=item.employment_type,
                start_date=item.start_date,
                end_date=item.end_date,
                description=item.description,
                technologies=item.technologies,
                is_verified=item.is_verified,
            )
            for item in items
        ]
        return self.details_repo.replace_items(
            CandidateExperience, profile.id, models
        )

    def list_certifications(self) -> List[CandidateCertification]:
        profile = self.get_or_create_profile()
        return self.details_repo.list_items(CandidateCertification, profile.id)

    def replace_certifications(
        self, items: List[CertificationItem]
    ) -> List[CandidateCertification]:
        profile = self.get_or_create_profile()
        models = [
            CandidateCertification(
                candidate_id=profile.id,
                name=item.name,
                issuing_organization=item.issuing_organization,
                issue_date=item.issue_date,
                credential_url=item.credential_url,
                is_verified=item.is_verified,
            )
            for item in items
        ]
        return self.details_repo.replace_items(
            CandidateCertification, profile.id, models
        )

    def get_summary(self) -> ProfileSummaryResponse:
        profile = self.get_or_create_profile()
        resumes = self.resume_repo.list_by_candidate(profile.id)
        primary_resume = next((r for r in resumes if r.is_primary), None)

        educations = self.details_repo.list_items(CandidateEducation, profile.id)
        skills = self.details_repo.list_items(CandidateSkill, profile.id)
        projects = self.details_repo.list_items(CandidateProject, profile.id)
        experiences = self.details_repo.list_items(CandidateExperience, profile.id)

        verified_skills_count = sum(1 for s in skills if s.is_verified)

        checks = [
            bool(profile.full_name and profile.full_name.strip()),
            bool(profile.email and profile.email.strip()),
            bool(profile.phone and profile.phone.strip()),
            bool(profile.location and profile.location.strip()),
            bool(profile.linkedin_url or profile.github_url or profile.portfolio_url),
            len(educations) > 0,
            verified_skills_count > 0,
            len(projects) > 0,
            len(resumes) > 0,
            primary_resume is not None,
        ]
        completion = int(round((sum(1 for c in checks if c) / len(checks)) * 100))

        return ProfileSummaryResponse(
            uploaded_resumes_count=len(resumes),
            primary_resume_id=primary_resume.id if primary_resume else None,
            primary_resume_filename=(
                primary_resume.original_filename if primary_resume else None
            ),
            primary_resume_status=(
                primary_resume.parsing_status if primary_resume else None
            ),
            profile_completion_percentage=completion,
            verified_skills_count=verified_skills_count,
            projects_count=len(projects),
            experience_count=len(experiences),
        )

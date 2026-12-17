from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "JobPilot AI"
    app_env: str = "development"
    debug: bool = True
    host: str = "127.0.0.1"
    port: int = 8000

    cors_origins: str = "http://127.0.0.1:5173,http://localhost:5173"

    database_url: str = (
        "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/jobpilot_ai"
    )

    storage_dir: Path = Field(default=PROJECT_ROOT / "storage")
    resumes_dir: Path = Field(default=PROJECT_ROOT / "storage" / "resumes")
    generated_docs_dir: Path = Field(
        default=PROJECT_ROOT / "storage" / "generated_documents"
    )
    proofs_dir: Path = Field(
        default=PROJECT_ROOT / "storage" / "application_proofs"
    )
    logs_dir: Path = Field(default=PROJECT_ROOT / "storage" / "logs")

    ollama_base_url: str = "http://127.0.0.1:11434"
    # Keep the default aligned with the lightweight model used on the local machine.
    ollama_model: str = "qwen2.5:1.5b"

    max_resume_size_mb: int = 10
    allowed_resume_extensions: tuple[str, ...] = (".pdf", ".docx")

    # Matching engine configuration (Phase 3)
    embedding_model_name: str = "all-MiniLM-L6-v2"
    match_weight_skills: float = 0.35
    match_weight_role: float = 0.25
    match_weight_education: float = 0.15
    match_weight_experience: float = 0.10
    match_weight_location: float = 0.10
    match_weight_employment: float = 0.05

    @property
    def cors_origin_list(self) -> List[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()

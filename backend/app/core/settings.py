"""Application settings read from environment variables (OPS-5, SEC-6)."""

from functools import lru_cache
from pathlib import Path
from typing import Final, Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
OPENAI_BASE_URL: Final = "https://api.openai.com/v1"


class Settings(BaseSettings):
    """All tuning values and connection details of the backend.

    Secrets come only from the environment or `.env` (SEC-6); every threshold,
    limit and model name is configurable here (OPS-5).
    Implements OPS-5, SEC-6.
    """

    model_config = SettingsConfigDict(env_file=".env", env_prefix="PROPBOT_", extra="ignore")

    # Database (D14: the application connects as the restricted propbot_app role).
    database_url: str = "postgresql+psycopg://propbot_app:propbot_app@localhost:5432/propbot"
    migration_database_url: str = "postgresql+psycopg://propbot_owner:propbot_owner@localhost:5432/propbot"
    app_db_role: str = "propbot_app"

    # Security (FR-13.2, FR-13.4, FR-13.6, SEC-7, SEC-8).
    jwt_secret: SecretStr = SecretStr("change-me")
    jwt_algorithm: str = "HS256"
    access_token_hours: int = 24
    invitation_token_hours: int = 48
    reset_token_minutes: int = 60
    bcrypt_rounds: int = 12
    password_min_length: int = 10
    lockout_max_failures: int = 5
    lockout_window_minutes: int = 15
    lockout_duration_minutes: int = 15
    auth_rate_limit_per_minute: int = 10
    ai_rate_limit_per_minute: int = 10

    # Uploads and storage (FR-1.1, FR-9.1, SEC-9).
    max_upload_mb: int = 50
    vault_root: Path = Path("/vault")
    clamav_host: str = "clamav"
    clamav_port: int = 3310
    clamav_timeout_seconds: int = 120

    # External services.
    chroma_host: str = "chromadb"
    chroma_port: int = 8000
    openai_api_key: SecretStr = SecretStr("")
    openai_timeout_seconds: float = 60.0
    openai_max_retries: int = 1
    llm_model: str = "gpt-4o-mini"
    # Temporary development switch (decision I76): any OpenAI-compatible provider. An empty key means the
    # OpenAI key; the defaults are the approved configuration (CON-3).
    llm_api_key: SecretStr = SecretStr("")
    llm_base_url: str = OPENAI_BASE_URL
    # Only for providers other than OpenAI (I79): pacing under a tokens-per-minute limit (0 = off) and the
    # reasoning effort sent to reasoning models ("" = provider default).
    llm_tokens_per_minute: int = 0
    llm_reasoning_effort: str = ""
    embedding_provider: Literal["openai", "local"] = "openai"
    embedding_model: str = "text-embedding-3-small"
    local_embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    ai_monthly_token_budget: int = 2_000_000
    ai_budget_warning_ratio: float = 0.8

    # Email (CI-2).
    smtp_host: str = "mailpit"
    smtp_port: int = 1025
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_use_tls: bool = False
    mail_sender: str = "PropBot <no-reply@propbot.local>"
    public_base_url: str = "https://localhost:8443"

    # Local models (SI-5) and RFP parsing (FR-1.3, FR-1.7, D3).
    classifier_model: str = "facebook/bart-large-mnli"
    spacy_model: str = "en_core_web_trf"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    reranker_batch_size: int = 32
    classifier_batch_size: int = 16
    classifier_max_tokens: int = 256
    classifier_input_chars: int = 1200
    model_cache_dir: Path = Path("/models")
    # Load the classifier and spaCy at start-up instead of on the first upload (FR-1.7, I89).
    preload_models: bool = True
    config_dir: Path = BACKEND_ROOT / "config"
    closing_date_dayfirst: bool = True
    local_timezone: str = "Asia/Karachi"
    requirement_min_words: int = 5
    # FR-1.7 turnaround targets, shown next to the measured parsing time (W-06).
    classified_target_seconds: int = 60
    extracted_target_seconds: int = 180

    # Checklist (FR-2.1, D11).
    checklist_chunk_chars: int = 12000
    checklist_parallel_calls: int = 4

    # Bid tasks (FR-17.1, FR-17.4). The deadline-alert window needs team confirmation (I85).
    task_checklist_item_offset_days: int = Field(default=14, ge=0)
    task_deadline_alert_days: int = Field(default=2, ge=0)
    task_check_interval_hours: float = Field(default=24.0, gt=0)

    # Compliance (FR-3.3, FR-3.9, FR-3.10, D8, D9).
    pc_tolerance: float = Field(default=0.10, ge=0.0, le=1.0)
    max_models_per_matrix: int = 3
    descriptive_fc_threshold: float = 0.70
    descriptive_pc_threshold: float = 0.50
    needs_review_threshold: float = 0.50
    retrieval_top_k: int = 5
    passage_chunk_chars: int = 600
    passage_chunk_overlap: int = 80

    # Operations (OPS-1, REL-1): failed health probes in a row before the API is restarted.
    health_failures_before_restart: int = 5
    log_dir: Path = Path("/var/log/propbot")
    log_retention_days: int = 30
    log_level: str = "INFO"
    cors_origins: list[str] = Field(default_factory=list)


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings object (the only allowed singleton)."""
    return Settings()

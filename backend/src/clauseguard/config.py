"""Application configuration via pydantic-settings.

All secrets and tunables come from environment variables or a .env file.
No value is hardcoded here except sensible defaults.
"""

from __future__ import annotations

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Database ---
    database_url: str = Field(
        default="postgresql+psycopg://clauseguard:clauseguard@localhost:5432/clauseguard",
        description="SQLAlchemy sync DSN (postgresql+psycopg://...)",
    )

    # --- Redis ---
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL",
    )

    # --- Stream / queue names ---
    redis_stream: str = Field(default="cg:jobs", description="Redis Streams key for job queue")
    redis_consumer_group: str = Field(default="cg-workers", description="Consumer group name")
    redis_dead_stream: str = Field(default="cg:jobs:dead", description="Dead-letter stream key")

    # --- Storage ---
    storage_dir: str = Field(
        default="./storage",
        description="Root directory for uploaded PDF files",
    )

    # --- Upload limits ---
    max_upload_bytes: int = Field(
        default=25 * 1024 * 1024,
        description="Maximum accepted PDF size in bytes (25 MB default)",
    )
    converter_url: str = Field(
        default="",
        description="Base URL of the Word-to-PDF converter. Empty means Word files are not accepted.",
    )
    converter_timeout_seconds: float = Field(
        default=90.0,
        description="How long to wait for one conversion. Keep it below lease_seconds.",
    )
    max_pages: int = Field(
        default=500,
        description="Maximum accepted page count per document",
    )
    max_documents_per_user: int = Field(
        default=0,
        ge=0,
        description="Documents one user may keep (0 = no limit). Re-uploading a duplicate does not count.",
    )

    # --- Worker / job settings ---
    lease_seconds: int = Field(
        default=120,
        description="How long a worker lease on a job lasts before another worker can claim it",
    )
    visibility_timeout_ms: int = Field(
        default=60_000,
        description="XAUTOCLAIM idle threshold in milliseconds",
    )
    max_attempts: int = Field(
        default=5,
        description="Max job attempts before marking dead (transient_exhausted)",
    )
    backoff_base_seconds: float = Field(
        default=2.0,
        description="Base for exponential backoff (seconds)",
    )
    backoff_cap_seconds: float = Field(
        default=300.0,
        description="Maximum backoff delay (seconds)",
    )
    requeue_after_seconds: int = Field(
        default=120,
        description="Sweeper re-enqueues jobs whose enqueued_at is older than this",
    )
    sweeper_interval_seconds: int = Field(
        default=10,
        description="How often the sweeper loop runs inside each worker (seconds)",
    )

    # --- OCR threshold ---
    ocr_chars_per_page_threshold: int = Field(
        default=20,
        description="If avg chars/page falls below this, set needs_ocr=true",
    )

    # --- Forensics ---
    forensics_enabled: bool = Field(
        default=True,
        description="Whether to run PDF forensics analysis after parsing",
    )
    forensics_budget_seconds: float = Field(
        default=20.0,
        description="Per-document time budget for forensics analysis (seconds)",
    )

    # --- Consistency ---
    consistency_enabled: bool = Field(
        default=True,
        description="Whether to run Module 4 consistency analysis after parsing",
    )
    consistency_budget_seconds: float = Field(
        default=10.0,
        description="Per-document time budget for consistency analysis (seconds)",
    )

    # --- Clause Classification & Key-Term Extraction (Module 5) ---
    clauses_enabled: bool = Field(
        default=True,
        description="Whether to run Module 5 clause classification and key-term extraction",
    )
    clauses_budget_seconds: float = Field(
        default=10.0,
        description="Per-document time budget for clause classification (seconds)",
    )

    # --- Environment & Security ---
    env: str = Field(
        default="development",
        validation_alias=AliasChoices("env", "app_env", "environment"),
        description="Environment: development | test | production",
    )
    beta_mode: bool = Field(
        default=False,
        description="Whether running in a shared beta deployment",
    )
    session_cookie_secure: bool | None = Field(
        default=None,
        validation_alias=AliasChoices("session_cookie_secure", "cookie_secure"),
        description="Explicit flag for cookie Secure attribute (defaults to is_production)",
    )
    secret_key: str = Field(
        default="insecure-dev-secret-key-clauseguard-replace",
        description="Secret key for signing and encryption",
    )
    pepper: str | None = Field(
        default=None,
        validation_alias=AliasChoices("pepper", "auth_pepper"),
        description="Optional pepper for argon2id password hashing",
    )
    cookie_name: str = Field(default="cg_session", description="Session cookie name")
    csrf_cookie_name: str = Field(default="cg_csrf", description="CSRF double-submit cookie name")
    frontend_base_url: str = Field(default="http://localhost:3000", description="Base URL of frontend application")
    public_base_url: str | None = Field(
        default=None,
        description=(
            "Public https URL the app is reached at (e.g. an HTTPS tunnel). When set it becomes "
            "FRONTEND_BASE_URL, is added to the allowed origins, and makes cookies Secure."
        ),
    )
    cors_allowed_origins: list[str] | str = Field(
        default=["http://localhost:3000"],
        description="Allowed CORS origins list or comma-separated string",
    )
    admin_emails: str = Field(
        default="",
        description="Comma-separated emails of administrators (e.g. beta feedback review). Empty means no admins.",
    )
    beta_invite_required: bool = Field(
        default=False,
        description="When true, signup needs a valid invite code (created by an admin).",
    )
    require_email_verification: bool = Field(
        default=True,
        validation_alias=AliasChoices("require_email_verification", "auth_require_email_verification"),
        description="Whether users must verify email before uploading/asking",
    )

    # --- Email & SMTP ---
    mail_backend: str = Field(
        default="console",
        validation_alias=AliasChoices("mail_backend", "auth_mailer_backend"),
        description="Mail backend: console | smtp",
    )
    mail_storage_dir: str = Field(default="./storage/mails", description="Directory to save outgoing mail in console mode")
    smtp_host: str = Field(default="", description="SMTP host")
    smtp_port: int = Field(default=587, description="SMTP port")
    smtp_username: str | None = Field(default=None, description="SMTP username")
    smtp_password: str | None = Field(default=None, description="SMTP password")
    smtp_use_tls: bool = Field(default=True, description="Use STARTTLS for SMTP")
    smtp_use_ssl: bool = Field(default=False, description="Use implicit TLS (SMTP_SSL, typically port 465)")
    smtp_from_email: str = Field(default="", description="Sender address for outgoing emails")
    smtp_from_name: str = Field(default="Aeqi", description="Display name for outgoing emails")
    smtp_reply_to: str | None = Field(default=None, description="Optional Reply-To address for outgoing emails")

    # --- CORS ---
    cors_origins: list[str] | str = Field(
        default=["http://localhost:3000"],
        description="Allowed CORS origins",
    )

    # --- Risk Scoring (Module 8) ---
    risk_weight_critical: int = Field(default=40, description="Weight for critical severity findings")
    risk_weight_high: int = Field(default=20, description="Weight for high severity findings")
    risk_weight_medium: int = Field(default=8, description="Weight for medium severity findings")
    risk_diminishing_rate: float = Field(default=0.25, description="Multiplier for repeated findings of same type")
    risk_type_cap_factor: float = Field(default=2.0, description="Cap multiplier on base weight per finding type")
    risk_high_threshold: int = Field(default=60, description="Score threshold for high risk band")
    risk_medium_threshold: int = Field(default=8, description="Score threshold for medium risk band")
    risk_tampering_high_escalation: bool = Field(default=True, description="Whether high severity tampering findings escalate to high band")
    risk_version: str = Field(default="1.1.0", description="Risk summary engine version")

    # --- Module 6: Ask ClauseGuard & LLM Provider ---
    llm_provider: str = Field(
        default="fake",
        description="LLM provider: none | fake | anthropic | openai | ollama",
    )
    llm_model: str = Field(
        default="claude-3-5-sonnet-20241022",
        description="Model identifier (e.g. claude-3-5-sonnet-20241022, gpt-4o, llama3)",
    )
    llm_api_key: str | None = Field(
        default=None,
        description="API key for commercial providers",
    )
    llm_api_base: str | None = Field(
        default=None,
        description="Custom base URL for OpenAI/Ollama/vLLM endpoints",
    )
    llm_base_url: str | None = Field(
        default=None,
        description="Alias for custom base URL (e.g. https://api.groq.com/openai/v1)",
    )
    llm_enabled: bool = Field(
        default=True,
        description="Master switch for LLM functionality",
    )
    llm_is_local: bool = Field(
        default=False,
        description="Whether the LLM provider runs locally without external network transfer",
    )
    llm_temperature: float = Field(
        default=0.0,
        description="Sampling temperature (0.0 for deterministic factual answers)",
    )
    llm_max_tokens: int = Field(
        default=1024,
        description="Maximum generation tokens per response",
    )
    llm_timeout_seconds: float = Field(
        default=30.0,
        description="Request timeout in seconds",
    )
    ask_streaming_enabled: bool = Field(
        default=True,
        description="Whether to support SSE streaming responses",
    )
    ask_rate_limit_per_minute: int = Field(
        default=20,
        description="Per-document rate limit for Ask questions per minute",
    )
    trusted_proxy_count: int = Field(
        default=0,
        ge=0,
        description="Number of reverse proxies that append to X-Forwarded-For (0 = ignore the header)",
    )
    debug_log_prompts: bool = Field(
        default=False,
        description="Whether to log full prompt text (NEVER enabled in production)",
    )

    @model_validator(mode="after")
    def _apply_public_base_url(self) -> Settings:
        if self.public_base_url:
            self.public_base_url = self.public_base_url.strip().rstrip("/")
            self.frontend_base_url = self.public_base_url
        return self

    @property
    def effective_llm_base_url(self) -> str | None:
        return self.llm_base_url or self.llm_api_base

    @property
    def admin_email_set(self) -> frozenset[str]:
        """Normalised (trimmed, lower-case) admin emails."""
        return frozenset(e.strip().lower() for e in self.admin_emails.split(",") if e.strip())

    @property
    def cors_origins_list(self) -> list[str]:
        raw = self.cors_allowed_origins if self.cors_allowed_origins else self.cors_origins
        origins = list(raw) if isinstance(raw, list) else [o.strip() for o in raw.split(",") if o.strip()]
        if self.public_base_url and self.public_base_url not in origins:
            origins.append(self.public_base_url)
        return origins

    @property
    def is_production(self) -> bool:
        return self.env.lower() in ("production", "prod")

    @property
    def is_shared_deployment(self) -> bool:
        return self.beta_mode or self.env.strip().lower() in (
            "production",
            "prod",
            "staging",
            "beta",
            "shared",
        )

    @property
    def cookie_secure(self) -> bool:
        if self.session_cookie_secure is not None:
            return self.session_cookie_secure
        return self.is_shared_deployment or (self.public_base_url or "").startswith("https://")


_settings: Settings | None = None


def get_settings() -> Settings:
    """Return a cached Settings instance, initializing on first call."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reset_settings() -> None:
    """Reset cached settings so next get_settings() re-reads environment."""
    global _settings
    _settings = None

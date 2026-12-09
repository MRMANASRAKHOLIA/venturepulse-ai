"""
VenturePulse AI – Application Configuration
All settings are read from environment variables (or a .env file).
"""
from __future__ import annotations

import secrets
from typing import Any, List, Optional

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # ── Application ──────────────────────────────────────────────────────────
    APP_NAME: str = "VenturePulse AI"
    APP_VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = Field(default_factory=lambda: secrets.token_hex(32))
    DEBUG: bool = False
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # ── Database ─────────────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://postgres@localhost:5432/venturepulse"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20

    # ── Redis / Celery ───────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    CELERY_TASK_SOFT_TIME_LIMIT: int = 300   # seconds
    CELERY_TASK_TIME_LIMIT: int = 600
    CELERY_MAX_RETRIES: int = 3
    CELERY_RETRY_BACKOFF_BASE: int = 60      # seconds, exponential base

    # ── Scheduler ────────────────────────────────────────────────────────────
    SCHEDULER_TIMEZONE: str = "Asia/Kolkata"
    SCHEDULER_COALESCE: bool = True
    SCHEDULER_MAX_INSTANCES: int = 1

    # ── AI Providers ─────────────────────────────────────────────────────────
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o"
    GOOGLE_AI_API_KEY: Optional[str] = None
    GOOGLE_AI_MODEL: str = "gemini-1.5-pro"
    AI_PROVIDER: str = "openai"                # openai | google | none
    AI_MAX_TOKENS: int = 4096
    AI_TEMPERATURE: float = 0.1
    AI_REQUEST_TIMEOUT: int = 60
    AI_DAILY_BUDGET_USD: float = 50.0
    AI_MAX_REQUESTS_PER_HOUR: int = 100

    # ── News Providers ───────────────────────────────────────────────────────
    NEWS_API_KEY: Optional[str] = None
    RSS_REQUEST_TIMEOUT: int = 30
    NEWS_DEDUP_HOURS: int = 48               # window for deduplication
    NEWS_RELEVANCE_THRESHOLD: float = 0.6
    NEWS_SENTIMENT_THRESHOLD: float = 0.7

    # ── Email / Notifications ────────────────────────────────────────────────
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_TLS: bool = True
    EMAIL_FROM: str = "noreply@venturepulse.ai"

    # ── Security ──────────────────────────────────────────────────────────────
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    ALGORITHM: str = "HS256"

    # ── Automation defaults ───────────────────────────────────────────────────
    MAX_CONCURRENT_WORKFLOWS: int = 10
    JOB_EXECUTION_TIMEOUT: int = 3600
    DEAD_LETTER_TTL_DAYS: int = 30
    FINDING_RETENTION_DAYS: int = 365
    REPORT_RETENTION_DAYS: int = 730
    AUDIT_LOG_RETENTION_DAYS: int = 730

    # ── Financial thresholds (defaults, user-configurable per workspace) ─────
    RUNWAY_WARNING_MONTHS: int = 6
    BURN_INCREASE_THRESHOLD_PCT: float = 0.20
    GROSS_MARGIN_DECLINE_THRESHOLD_PCT: float = 0.05
    CAC_INCREASE_THRESHOLD_PCT: float = 0.15
    LTV_CAC_WARNING_RATIO: float = 2.0
    CHURN_INCREASE_THRESHOLD_PCT: float = 0.02
    MRR_DECLINE_THRESHOLD_PCT: float = 0.05

    # ── Demo mode ────────────────────────────────────────────────────────────
    DEMO_MODE: bool = False
    DEMO_SEED: int = 42

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Any) -> List[str]:
        if isinstance(v, str):
            return [i.strip() for i in v.split(",")]
        return v


settings = Settings()

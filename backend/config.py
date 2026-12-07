"""Application configuration supporting SQLite (dev) and PostgreSQL (prod)."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SQLITE_URL = f"sqlite:///{(BASE_DIR / 'library.db').as_posix()}"


class Settings:
    """Centralized environment-driven application settings."""

    def __init__(self) -> None:
        self.app_name: str = os.getenv("APP_NAME", "Intelligent Library Management System")
        self.app_version: str = os.getenv("APP_VERSION", "2.0.0")
        self.environment: str = os.getenv("ENVIRONMENT", "development")

        raw_db_url = os.getenv("DATABASE_URL", DEFAULT_SQLITE_URL)
        # Normalize postgres:// -> postgresql+psycopg:// for SQLAlchemy 2 + psycopg3
        if raw_db_url.startswith("postgres://"):
            raw_db_url = raw_db_url.replace("postgres://", "postgresql+psycopg://", 1)
        elif raw_db_url.startswith("postgresql://") and "+psycopg" not in raw_db_url:
            raw_db_url = raw_db_url.replace("postgresql://", "postgresql+psycopg://", 1)
        self.database_url: str = raw_db_url

        self.jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "gmu-ue25cs2301-dev-secret-key-change-in-prod-2026")
        self.jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
        self.access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480"))

        self.loan_days: int = int(os.getenv("LOAN_DAYS", "14"))
        self.renewal_days: int = int(os.getenv("RENEWAL_DAYS", "7"))
        self.max_renewals: int = int(os.getenv("MAX_RENEWALS", "2"))
        self.fine_per_day_inr: float = float(os.getenv("FINE_PER_DAY_INR", "10.0"))

        self.smtp_host: str = os.getenv("SMTP_HOST", "")
        self.smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_user: str = os.getenv("SMTP_USER", "")
        self.smtp_password: str = os.getenv("SMTP_PASSWORD", "")
        self.smtp_from: str = os.getenv("SMTP_FROM", "library@gmu.edu.in")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

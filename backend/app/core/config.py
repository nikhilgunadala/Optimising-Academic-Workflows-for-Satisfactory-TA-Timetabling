import os
from enum import Enum
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class CurricularYearPolicy(str, Enum):
    STRICT = "STRICT"
    PERMISSIVE_AUDIT = "PERMISSIVE_AUDIT"


class Environment(str, Enum):
    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"


class Settings(BaseSettings):
    PROJECT_NAME: str = "University M.Tech & Ph.D. Lab Timetable Allocation and Management System"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: Environment = Environment.DEVELOPMENT

    # Database URLs (supports async & sync)
    DATABASE_URL: str = "sqlite+aiosqlite:///./app.db"
    SYNC_DATABASE_URL: Optional[str] = "sqlite:///./app.db"

    # Upstream Validation Policy
    CURRICULAR_YEAR_POLICY: CurricularYearPolicy = CurricularYearPolicy.STRICT

    # Security
    SECRET_KEY: str = "super-secret-development-key-change-in-production-32chars"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days for stable admin/student sessions
    OTP_EXPIRE_MINUTES: int = 60  # 1 hour for OTP verification
    OTP_MAX_ATTEMPTS: int = 3

    # Google Sheets Integration
    GOOGLE_SERVICE_ACCOUNT_FILE: Optional[str] = None
    GOOGLE_SERVICE_ACCOUNT_INFO: Optional[str] = None
    GOOGLE_SHEETS_SPREADSHEET_ID: Optional[str] = None
    GOOGLE_SHEETS_WORKSHEET_NAME: str = "Form Responses 1"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    @property
    def is_sqlite(self) -> bool:
        return "sqlite" in self.DATABASE_URL


settings = Settings()


from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_ROOT.parent


class Settings(BaseSettings):
    APP_NAME: str = "DataDoctor AI"
    APP_TAGLINE: str = "Your Intelligent Data Health Assistant"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"

    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "datadoctor"

    JWT_SECRET_KEY: str = "datadoctor-dev-secret-change-in-production-9f8e7d6c5b4a"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173"
    MAX_UPLOAD_SIZE_MB: int = 50

    AI_PROVIDER: str = "ollama"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"
    OLLAMA_TIMEOUT_SECONDS: float = 60.0

    DEFAULT_AI_PROVIDER: str = "ollama"
    DEFAULT_AI_MODEL: str = ""
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    OLLAMA_HOST: str = "http://localhost:11434"

    FRONTEND_URL: str = "http://localhost:3000"
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    SMTP_FROM_NAME: str = "DataDoctor AI"
    SMTP_USE_TLS: bool = True

    ENABLE_DEMO_USER: bool = True
    DEMO_USER_NAME: str = "Demo Analyst"
    DEMO_USER_EMAIL: str = "example123@gmail.com"
    DEMO_USER_PASSWORD: str = "example123"

    ENABLE_ADMIN_SEED: bool = True
    ADMIN_NAME: str = "System Administrator"
    ADMIN_EMAIL: str = "admin@gmail.com"
    ADMIN_PASSWORD: str = "admin123"
    LOGIN_LOG_RETENTION_DAYS: int = 90

    UPLOAD_DIR: Path = BACKEND_ROOT / "uploads"
    CLEANED_DIR: Path = BACKEND_ROOT / "cleaned"
    REPORTS_DIR: Path = BACKEND_ROOT / "reports"

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def smtp_configured(self) -> bool:
        return bool(self.SMTP_HOST and self.SMTP_USERNAME and self.SMTP_PASSWORD)


@lru_cache()
def get_settings() -> Settings:
    settings = Settings()
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    settings.CLEANED_DIR.mkdir(parents=True, exist_ok=True)
    settings.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    return settings

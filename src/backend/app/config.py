"""Application settings loaded from environment variables or .env."""

from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    """Typed configuration for database, CORS, and scraper behavior."""

    app_name: str = "Internship & Skill Management System"
    app_env: str = "development"
    debug: bool = True

    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "internship_dev"
    db_password: str = ""
    db_name: str = "internship_skill_db"
    database_url: str = ""

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    jwt_secret_key: str = "dev-insecure-change-me-in-env-local-secret-key"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440
    scraper_timeout_seconds: int = 12
    scraper_request_delay_seconds: float = 0.2
    scraper_user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def effective_database_url(self) -> str:
        """Return explicit DATABASE_URL or construct a MySQL+PyMySQL URL."""
        if self.database_url.strip():
            raw_url = self.database_url.strip()
            if raw_url.startswith("mysql://"):
                return "mysql+pymysql://" + raw_url[len("mysql://"):]
            if raw_url.startswith("mysql+mysqldb://"):
                return "mysql+pymysql://" + raw_url[len("mysql+mysqldb://"):]
            return raw_url

        encoded_user = quote_plus(self.db_user)
        encoded_password = quote_plus(self.db_password)
        return (
            f"mysql+pymysql://{encoded_user}:{encoded_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}?charset=utf8mb4"
        )

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins and strip trailing slashes."""
        return [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()

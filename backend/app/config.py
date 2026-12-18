from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
from pathlib import Path
import logging
import secrets
from cryptography.fernet import Fernet

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent  # .../backend
ROOT_DIR = BASE_DIR.parent  # repository root


def _resolve_sqlite_url(raw_url: str) -> str:
    """Resolve relative sqlite:/// paths against backend/ so CWD never splits DB files."""
    if not raw_url.startswith("sqlite:///"):
        return raw_url
    path_part = raw_url[len("sqlite:///"):]
    if not path_part or path_part == ":memory:":
        return raw_url
    db_path = Path(path_part)
    if not db_path.is_absolute():
        db_path = (BASE_DIR / db_path).resolve()
    return f"sqlite:///{db_path.as_posix()}"


class Settings(BaseSettings):
    # Secrets are read from environment / .env — never hardcoded in source code.
    SECRET_KEY: str = ""
    FERNET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # Database configuration:
    # - DATABASE_URL takes full SQLAlchemy URL (e.g. sqlite:////data/fitguide.db or postgresql://...)
    # - DATABASE_PATH optionally specifies a SQLite file path when DATABASE_URL is unset
    DATABASE_URL: str = ""
    DATABASE_PATH: str = ""

    # LLM configuration
    GEMINI_API_KEY: str = ""
    LLM_PROVIDER: str = "gemini"
    LLM_MOCK_FALLBACK: bool = True

    # Server & static frontend configuration
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    FRONTEND_DIST_DIR: str = ""
    ENVIRONMENT: str = "development"
    PORT: int = 8000

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    def model_post_init(self, __context) -> None:
        if not self.SECRET_KEY:
            self.SECRET_KEY = secrets.token_urlsafe(32)
            logger.warning(
                "SECRET_KEY is not set in environment; generated an ephemeral key. "
                "Set SECRET_KEY in production so sessions persist across restarts."
            )
        if not self.FERNET_KEY:
            self.FERNET_KEY = Fernet.generate_key().decode("utf-8")
            logger.warning(
                "FERNET_KEY is not set in environment; generated an ephemeral key. "
                "Set FERNET_KEY in production so encrypted health fields remain decryptable."
            )

    @property
    def resolved_database_url(self) -> str:
        if self.DATABASE_URL.strip():
            return _resolve_sqlite_url(self.DATABASE_URL.strip())
        if self.DATABASE_PATH.strip():
            db_path = Path(self.DATABASE_PATH.strip())
            if not db_path.is_absolute():
                db_path = (BASE_DIR / db_path).resolve()
            return f"sqlite:///{db_path.as_posix()}"
        default_db = (BASE_DIR / "fitguide.db").resolve()
        return f"sqlite:///{default_db.as_posix()}"

    @property
    def frontend_dist_path(self) -> Path:
        if self.FRONTEND_DIST_DIR.strip():
            dist = Path(self.FRONTEND_DIST_DIR.strip())
            if not dist.is_absolute():
                dist = (ROOT_DIR / dist).resolve()
            return dist
        return (ROOT_DIR / "frontend" / "dist").resolve()

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()

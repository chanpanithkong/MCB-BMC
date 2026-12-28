from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore", env_ignore_empty=True)

    APP_NAME: str = "Money Changer Business Licensing System"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "development"
    TZ: str = "Asia/Phnom_Penh"

    # Default to local SQLite async for instant zero-config local dev; overridden by DATABASE_URL in Docker/Prod
    DATABASE_URL: str = "sqlite+aiosqlite:///./mbl_dev.db"

    JWT_SECRET_KEY: str = "mbl_dev_only_secret_change_in_production_min_32_chars"
    # The key before the last change, still accepted until its tokens run out (SEC-02: change the key every 90 days)
    JWT_PREVIOUS_SECRET_KEY: str = ""
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    # SEC-03: a session ends after 30 idle minutes and after 12 hours in any case
    SESSION_IDLE_MINUTES: int = 30
    SESSION_MAX_HOURS: int = 12
    # SEC-28: every member of staff signs in with a second factor. Only a test system may switch this off.
    REQUIRE_MFA: bool = True

    # Role of the database owner, used only at start-up to create tables and row-level security (app/prepare_db.py)
    OWNER_DATABASE_URL: str = ""
    # Set in Docker, where that step has run before the application starts
    TABLES_READY: bool = False

    # Encrypts staged Access rows and identity numbers (SEC-33). Keep it apart from the database backups.
    DATA_ENCRYPTION_KEY: str = ""
    # Temporary migration window only (SRS Appendix J)
    ACCESS_IMPORT_ENABLED: bool = False
    COLLECTIONS_ENABLED: bool = False

    # Where this installation really keeps its data, compared with the approved residency rules every day (SEC-41),
    # e.g. {"primary": "KH-PNH", "objects": "KH-PNH", "logs": "KH-PNH", "queues": "KH-PNH", "backups": "KH-PNH"}
    DATA_REGIONS: dict[str, str] = {}
    # Region of this very installation. Needed as soon as service sites are registered: only the primary site issues (FR-156)
    SERVICE_REGION: str = ""
    # Completed erasures are also written here, outside the database, and repeated after a restore (FR-150)
    ERASURE_LEDGER_DIR: str = "./erasure_ledger"

    # Testing only: sign-in with the published passwords of SEED_USERS, and their list on the sign-in page
    ALLOW_DEMO_LOGINS: bool = False

    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "http://localhost",
    ]

    UPLOAD_DIR: str = "./uploads"
    MINIO_ENDPOINT: str = ""
    MINIO_PUBLIC_ENDPOINT: str = ""
    MINIO_ACCESS_KEY: str = ""
    MINIO_SECRET_KEY: str = ""
    # ClamAV. Files that it has not checked cannot be opened or accepted (SEC-17)
    SCANNER_HOST: str = ""
    SCANNER_PORT: int = 3310

    # Written by ops/backup.sh; empty or missing folder = no backup checks (local development)
    BACKUP_DIR: str = ""

    ENABLE_BACKGROUND_WORKER: bool = True
    HOUSEKEEPING_INTERVAL_SECONDS: int = 300

    # Staff alerts by Telegram, webhook, SMS and email
    MESSAGING_ENABLED: bool = True
    MESSAGING_SECRET_KEY: str = ""
    MESSAGING_INTERVAL_SECONDS: int = 15


@lru_cache
def get_settings() -> Settings:
    return Settings()

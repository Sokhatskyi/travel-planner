from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    # Application
    APP_ENV: str = "local"
    LOG_LEVEL: str = "INFO"

    # Database (async SQLAlchemy + asyncpg)
    DATABASE_URL: str
    TEST_DATABASE_URL: str | None = None

    # Art Institute of Chicago API
    ARTIC_API_BASE_URL: str = "https://api.artic.edu/api/v1"
    ARTIC_HTTP_TIMEOUT: float = 10.0

    # Response cache (in-memory TTL)
    CACHE_TTL_SECONDS: int = 300

    # Basic auth (guards write endpoints). No password default: the app must be
    # given an explicit secret rather than silently booting with a known one.
    BASIC_AUTH_USERNAME: str = "admin"
    BASIC_AUTH_PASSWORD: str
    AUTH_ENABLED_FOR_READS: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    gemini_api_key: str = ""
    newsapi_key: str = ""
    supabase_url: str = ""
    supabase_service_key: str = ""
    supabase_anon_key: str = ""
    database_url: str = ""
    upstash_redis_rest_url: str = ""
    upstash_redis_rest_token: str = ""
    supabase_storage_url: str = ""
    environment: str = "development"
    # Comma-separated origins for browser clients (required with allow_credentials=True). Empty → localhost defaults in main.py.
    cors_origins: str = ""

    # Models
    # Use a model that supports embedContent on the Gemini API (v1beta). See gemini_svc._resolve_embed_model_id.
    gemini_embed_model: str = "gemini-embedding-001"
    gemini_chat_model: str = "gemini-2.5-flash"
    gemini_lite_model: str = "gemini-2.5-flash-lite"

    ingest_interval_minutes: int = 15
    search_cache_ttl_seconds: int = 300
    # Ingestion: parallel article workers (each hits Gemini several times). Lower if you see 429 quota errors.
    ingest_worker_concurrency: int = 2
    # Gemini API: retry with backoff on 429 RESOURCE_EXHAUSTED / 503
    gemini_retry_max_attempts: int = 6
    gemini_retry_base_seconds: float = 2.0

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, v: object) -> str:
        if v is None:
            return ""
        if not isinstance(v, str):
            return str(v)
        s = v.strip()
        # asyncpg expects postgresql:// ; some dashboards emit postgres://
        if s.startswith("postgres://"):
            s = "postgresql://" + s[len("postgres://") :]
        return s


@lru_cache
def get_settings() -> Settings:
    return Settings()

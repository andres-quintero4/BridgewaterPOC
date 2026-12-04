from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    redis_url: str = "redis://localhost:6379/0"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    gemini_timeout_seconds: float = 90
    # Optional second parser provider; the "openai" parser is enabled only when a key is set.
    openai_api_key: str = ""
    openai_model: str = "gpt-5-mini"
    openai_timeout_seconds: float = 90
    ai_max_concurrency: int = 4
    summary_max_chars: int = 200_000

    max_upload_mb: int = 10
    max_files_per_request: int = 10
    result_ttl_seconds: int = 86_400

    max_attempts: int = 3
    # Hard cap per job; claim_idle_ms must exceed it or a healthy worker's job is taken over.
    job_timeout_seconds: float = 240
    claim_idle_ms: int = 300_000
    worker_block_ms: int = 5_000

    @model_validator(mode="after")
    def _claim_idle_exceeds_job_timeout(self) -> "Settings":
        if self.claim_idle_ms <= self.job_timeout_seconds * 1000:
            raise ValueError("claim_idle_ms must be greater than job_timeout_seconds * 1000")
        return self

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

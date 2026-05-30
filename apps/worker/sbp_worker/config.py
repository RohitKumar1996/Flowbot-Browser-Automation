from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://sbp:sbp@localhost:5432/sbp"
    redis_url: str = "redis://localhost:6379/0"
    anthropic_api_key: str = ""
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "repair_patches"
    playwright_headless: bool = True
    run_timeout_s: int = 120
    max_repairs_per_run: int = 3
    log_level: str = "info"

    @property
    def use_real_llm(self) -> bool:
        return bool(self.anthropic_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Smart Insurance Medical Booking"
    app_version: str = "2.0.0"
    database_url: str = "postgresql+asyncpg://insurance:insurancepass@localhost:5433/insurance"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    chat_provider: str = "gemini"

    max_history_turns: int = 40
    max_tool_iterations: int = 6
    max_chat_sessions: int = 1000


@lru_cache
def get_settings() -> Settings:
    return Settings()

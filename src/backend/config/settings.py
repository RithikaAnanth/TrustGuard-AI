from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "TrustGuard AI"
    database_url: str = "sqlite:///./trustguard.db"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    llm_timeout_seconds: float = Field(default=30.0, gt=0)
    max_transcript_chars: int = 100_000

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

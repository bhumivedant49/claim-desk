import os
from typing import Optional
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Ensure .env explicitly overrides any stale shell/system environment variables
for env_path in [".env", "../.env", "backend/.env"]:
    if os.path.isfile(env_path):
        load_dotenv(env_path, override=True)


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./claimdesk.db"
    JWT_SECRET: str = "supersecretjwtkeyforclaimdeskapichangeinproduction12345"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: float = 1.0


    # Google Gemini
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # OpenRouter
    OPENROUTER_API_KEY: Optional[str] = None
    OPENROUTER_MODEL: str = "google/gemma-4-26b-a4b-it:free"
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"

    SEED_ON_STARTUP: bool = True
    PORT: int = 8000

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env", "backend/.env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()

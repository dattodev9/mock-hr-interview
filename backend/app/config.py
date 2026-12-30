import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    PROJECT_NAME: str = "Mock HR Interview API"
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'mock_hr_interview.db'}"
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    # HR sign-in. Both values must be set, otherwise HR routes stay closed.
    HR_PASSWORD: str = ""
    HR_TOKEN_SECRET: str = ""
    HR_TOKEN_TTL_SECONDS: int = 8 * 60 * 60
    # Seeded token for the one public candidate demo link; other links are random.
    DEMO_CANDIDATE_TOKEN: str = "demo"
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    model_config = SettingsConfigDict(
        env_file=[".env", str(BASE_DIR / ".env")],
        env_file_encoding="utf-8",
        extra="allow",
    )

settings = Settings()

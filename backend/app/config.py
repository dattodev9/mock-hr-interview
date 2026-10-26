import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    PROJECT_NAME: str = "MockHR Hiring System API"
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'mockhr.db'}"
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://mock-hr-interview.vercel.app",
    ]

    model_config = SettingsConfigDict(
        env_file=[".env", str(BASE_DIR / ".env")],
        env_file_encoding="utf-8",
        extra="allow",
    )

settings = Settings()

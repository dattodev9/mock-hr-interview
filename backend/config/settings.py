"""Django settings, configured through environment variables or a .env file."""
import json
import os
from pathlib import Path

from django.core.management.utils import get_random_secret_key
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR.parent / ".env")


def env_list(name: str, default: str) -> list[str]:
    """Comma-separated or JSON list."""
    raw = os.getenv(name) or default
    if raw.startswith("["):
        return json.loads(raw)
    return [item.strip() for item in raw.split(",") if item.strip()]


DEBUG = os.getenv("DEBUG") == "1"
# No cookies or sessions use this key, so a per-process value is enough when unset.
SECRET_KEY = os.getenv("SECRET_KEY") or get_random_secret_key()
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
if os.getenv("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS.append(os.environ["RENDER_EXTERNAL_HOSTNAME"])

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "rest_framework",
    "corsheaders",
    "interview",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
APPEND_SLASH = False
USE_TZ = True
TIME_ZONE = "UTC"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.getenv("SQLITE_PATH") or BASE_DIR / "db.sqlite3",
        "OPTIONS": {"init_command": "PRAGMA journal_mode=WAL", "timeout": 20},
    }
}

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
    "EXCEPTION_HANDLER": "interview.errors.exception_handler",
}

CORS_ALLOWED_ORIGINS = env_list("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000,https://mock-hr-interview.vercel.app")

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR") or BASE_DIR / "uploads")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
# HR sign-in. Both values must be set, otherwise HR routes stay closed.
HR_PASSWORD = os.getenv("HR_PASSWORD", "")
HR_TOKEN_SECRET = os.getenv("HR_TOKEN_SECRET", "")
HR_TOKEN_TTL_SECONDS = 8 * 60 * 60
# Read-only HR access without a password, for the public demo.
HR_DEMO_ENABLED = os.getenv("HR_DEMO_ENABLED", "true").lower() == "true"
# The one public candidate demo link; other links are random.
DEMO_CANDIDATE_TOKEN = "demo"

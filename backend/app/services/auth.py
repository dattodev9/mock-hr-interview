"""Minimal HR authentication: a shared password exchanged for a signed, expiring token."""
import base64
import hashlib
import hmac
import time
from typing import Optional

from fastapi import Header, HTTPException, status

from backend.app.config import settings


def _sign(payload: str) -> str:
    # The password is part of the key, so changing it invalidates issued tokens.
    key = f"{settings.HR_TOKEN_SECRET}:{settings.HR_PASSWORD}".encode()
    return hmac.new(key, payload.encode(), hashlib.sha256).hexdigest()


def is_configured() -> bool:
    return bool(settings.HR_PASSWORD and settings.HR_TOKEN_SECRET)


def check_password(password: str) -> bool:
    return hmac.compare_digest(password.encode(), settings.HR_PASSWORD.encode())


def create_token(email: str) -> str:
    expires = int(time.time()) + settings.HR_TOKEN_TTL_SECONDS
    payload = base64.urlsafe_b64encode(f"{expires}|{email}".encode()).decode()
    return f"{payload}.{_sign(payload)}"


def require_hr(authorization: Optional[str] = Header(None)) -> str:
    """FastAPI dependency. Returns the signed-in HR email or raises 401."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="HR sign-in required.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not is_configured() or not authorization or not authorization.startswith("Bearer "):
        raise unauthorized
    payload, _, signature = authorization[len("Bearer "):].partition(".")
    if not hmac.compare_digest(signature.encode(), _sign(payload).encode()):
        raise unauthorized
    expires, _, email = base64.urlsafe_b64decode(payload).decode().partition("|")
    if int(expires) < time.time():
        raise unauthorized
    return email

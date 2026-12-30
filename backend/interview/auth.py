"""Shared HR password exchanged for a signed, expiring token (django.core.signing)."""
import hmac

from django.conf import settings
from django.core import signing
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import SAFE_METHODS, BasePermission

SALT = "hr-token"
DEMO_SALT = "hr-demo"
DEMO_VIEWER = "demo-viewer"


def _key() -> str:
    # The password is part of the key, so changing it invalidates issued tokens.
    return f"{settings.HR_TOKEN_SECRET}:{settings.HR_PASSWORD}"


def is_configured() -> bool:
    return bool(settings.HR_PASSWORD and settings.HR_TOKEN_SECRET)


def check_password(password: str) -> bool:
    return hmac.compare_digest(password.encode(), settings.HR_PASSWORD.encode())


def create_token(email: str) -> str:
    return signing.dumps(email, key=_key(), salt=SALT)


def _demo_key() -> str:
    return settings.HR_TOKEN_SECRET or settings.SECRET_KEY


def create_demo_token() -> str:
    return signing.dumps(DEMO_VIEWER, key=_demo_key(), salt=DEMO_SALT)


def _load_demo(token: str) -> bool:
    if not settings.HR_DEMO_ENABLED:
        return False
    try:
        signing.loads(token, key=_demo_key(), salt=DEMO_SALT, max_age=settings.HR_TOKEN_TTL_SECONDS)
    except signing.BadSignature:
        return False
    return True


class HRAuthentication(BaseAuthentication):
    def authenticate(self, request):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return None
        if _load_demo(header[7:]):
            return DEMO_VIEWER, DEMO_VIEWER
        if not is_configured():
            return None
        try:
            email = signing.loads(header[7:], key=_key(), salt=SALT,
                                  max_age=settings.HR_TOKEN_TTL_SECONDS)
        except signing.BadSignature:
            raise AuthenticationFailed("HR sign-in required.")
        return email, None

    def authenticate_header(self, request):
        return "Bearer"  # makes DRF answer 401 instead of 403


class IsHR(BasePermission):
    message = "HR sign-in required."

    def has_permission(self, request, view):
        if request.auth == DEMO_VIEWER and request.method not in SAFE_METHODS:
            self.message = "The demo account is read-only."
            return False
        return bool(request.user)

"""Shared HR password exchanged for a signed, expiring token (django.core.signing)."""
import hmac

from django.conf import settings
from django.core import signing
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import BasePermission

SALT = "hr-token"


def _key() -> str:
    # The password is part of the key, so changing it invalidates issued tokens.
    return f"{settings.HR_TOKEN_SECRET}:{settings.HR_PASSWORD}"


def is_configured() -> bool:
    return bool(settings.HR_PASSWORD and settings.HR_TOKEN_SECRET)


def check_password(password: str) -> bool:
    return hmac.compare_digest(password.encode(), settings.HR_PASSWORD.encode())


def create_token(email: str) -> str:
    return signing.dumps(email, key=_key(), salt=SALT)


class HRAuthentication(BaseAuthentication):
    def authenticate(self, request):
        header = request.headers.get("Authorization", "")
        if not is_configured() or not header.startswith("Bearer "):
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
        return bool(request.user)

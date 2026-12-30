from rest_framework.exceptions import ValidationError
from rest_framework.views import exception_handler as drf_exception_handler


def exception_handler(exc, context):
    """Keep every error shaped as {"detail": "..."}; validation errors use 422."""
    response = drf_exception_handler(exc, context)
    if response is not None and isinstance(exc, ValidationError):
        data = response.data
        if isinstance(data, dict):
            parts = [f"{field}: {' '.join(map(str, msgs))}" for field, msgs in data.items()]
        else:
            parts = [str(item) for item in data]
        response.data = {"detail": "; ".join(parts)}
        response.status_code = 422
    return response

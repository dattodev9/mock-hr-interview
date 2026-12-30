from django.http import JsonResponse
from django.urls import include, path

urlpatterns = [
    path("", lambda request: JsonResponse({"message": "Mock HR Interview API"})),
    path("health", lambda request: JsonResponse({"status": "ok"})),
    path("api/v1/", include("interview.urls")),
]

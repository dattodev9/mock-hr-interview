import pytest
from fastapi.testclient import TestClient

from backend.app.config import settings

PROTECTED = [
    ("get", "/api/v1/hr/roles"),
    ("get", "/api/v1/hr/candidates"),
    ("get", "/api/v1/hr/candidates/C_TEST_01"),
    ("get", "/api/v1/hr/benchmark"),
    ("get", "/api/v1/hr/answers/A_1/audio"),
    ("post", "/api/v1/hr/answers/A_1/override"),
    ("post", "/api/v1/hr/scoring-jobs/job_1/retry"),
]


@pytest.mark.parametrize("method,path", PROTECTED)
def test_hr_routes_reject_anonymous_callers(client: TestClient, method: str, path: str):
    assert getattr(client, method)(path).status_code == 401


def test_forged_token_is_rejected(client: TestClient):
    response = client.get("/api/v1/hr/roles", headers={"Authorization": "Bearer abc.def"})
    assert response.status_code == 401


def test_expired_token_is_rejected(client: TestClient, monkeypatch):
    monkeypatch.setattr(settings, "HR_TOKEN_TTL_SECONDS", -1)
    login = client.post("/api/v1/hr/login", json={"email": "a@example.com", "password": "test-password"})
    headers = {"Authorization": f"Bearer {login.json()['token']}"}
    assert client.get("/api/v1/hr/roles", headers=headers).status_code == 401


def test_wrong_password_is_rejected(client: TestClient):
    response = client.post("/api/v1/hr/login", json={"email": "a@example.com", "password": "nope"})
    assert response.status_code == 401


def test_login_is_closed_when_not_configured(client: TestClient, monkeypatch):
    monkeypatch.setattr(settings, "HR_PASSWORD", "")
    response = client.post("/api/v1/hr/login", json={"email": "a@example.com", "password": "x"})
    assert response.status_code == 503


def test_uploads_are_not_served_publicly(client: TestClient):
    assert client.get("/uploads/audio/anything.m4a").status_code == 404

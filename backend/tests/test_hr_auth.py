import pytest

PROTECTED = [
    ("get", "/api/v1/hr/roles"),
    ("get", "/api/v1/hr/candidates"),
    ("get", "/api/v1/hr/candidates/C_TEST_01"),
    ("get", "/api/v1/hr/benchmark"),
    ("get", "/api/v1/hr/answers/A_1/audio"),
    ("post", "/api/v1/hr/answers/A_1/override"),
    ("post", "/api/v1/hr/scoring-jobs/job_1/retry"),
]
LOGIN = "/api/v1/hr/login"


def login(client, password="test-password"):
    return client.post(LOGIN, {"email": "a@example.com", "password": password}, format="json")


@pytest.mark.parametrize("method,path", PROTECTED)
def test_hr_routes_reject_anonymous_callers(client, method, path):
    assert getattr(client, method)(path).status_code == 401


def test_forged_token_is_rejected(client):
    assert client.get("/api/v1/hr/roles", HTTP_AUTHORIZATION="Bearer abc:def:ghi").status_code == 401


def test_expired_token_is_rejected(client, settings):
    token = login(client).json()["token"]
    settings.HR_TOKEN_TTL_SECONDS = -1
    assert client.get("/api/v1/hr/roles", HTTP_AUTHORIZATION=f"Bearer {token}").status_code == 401


def test_changing_password_revokes_tokens(client, settings):
    token = login(client).json()["token"]
    settings.HR_PASSWORD = "new-password"
    assert client.get("/api/v1/hr/roles", HTTP_AUTHORIZATION=f"Bearer {token}").status_code == 401


def test_wrong_password_is_rejected(client):
    assert login(client, "nope").status_code == 401


def test_login_is_closed_when_not_configured(client, settings):
    settings.HR_PASSWORD = ""
    assert login(client, "x").status_code == 503


def test_uploads_are_not_served_publicly(client):
    assert client.get("/uploads/audio/anything.m4a").status_code == 404

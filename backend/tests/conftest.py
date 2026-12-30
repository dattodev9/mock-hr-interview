import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from interview.models import Answer, Candidate, Question, Role, ScoringJob


@pytest.fixture(autouse=True)
def test_settings(settings, tmp_path):
    settings.HR_PASSWORD = "test-password"
    settings.HR_TOKEN_SECRET = "test-secret"
    settings.UPLOAD_DIR = tmp_path
    settings.GROQ_API_KEY = ""


@pytest.fixture
def seeded(db):
    role = Role.objects.create(id="role_backend_test", slug="backend-engineer",
                               title="Backend Engineer", department="Engineering")
    for n in (1, 2):
        Question.objects.create(id=f"Q{n}", prompt=f"Question {n}?", rubric_1="a", rubric_2="b",
                                rubric_3="c", rubric_4="d", order_index=n)
    return Candidate.objects.create(id="C_TEST_01", full_name="Alex River", email="alex@example.com",
                                    role=role, access_token="tok_test_alex")


@pytest.fixture
def client(seeded):
    return APIClient()


@pytest.fixture
def hr_client(seeded):
    api = APIClient()
    token = api.post("/api/v1/hr/login", {"email": "reviewer@example.com", "password": "test-password"},
                     format="json").json()["token"]
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return api


@pytest.fixture
def make_answer(seeded):
    def make(question_id="Q1", text="My answer text", **job):
        answer = Answer.objects.create(id=f"A_{question_id}", candidate=seeded, question_id=question_id,
                                       text_content=text, submitted_at=timezone.now())
        if job:
            ScoringJob.objects.create(answer=answer, **job)
        return answer
    return make

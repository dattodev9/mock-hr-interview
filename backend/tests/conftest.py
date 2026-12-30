import pytest
from typing import Generator
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy.pool import StaticPool

from backend.app.config import settings
from backend.app.main import app
from backend.app.database import get_session
from backend.app.models import Role, Question, Candidate, Answer, ScoringJob, HROverride

@pytest.fixture(name="session")
def session_fixture() -> Generator[Session, None, None]:
    """In-memory SQLite session with full table schema."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        # Seed baseline fixture data for contract tests
        role = Role(
            id="role_backend_test",
            slug="backend-engineer",
            title="Backend Engineer",
            department="Engineering",
        )
        session.add(role)
        session.flush()

        q1 = Question(
            id="Q1",
            prompt="Tell us about a piece of work you are proud of. What was your part in it?",
            rubric_1="Cannot name a piece of work, or describes team work.",
            rubric_2="Names a piece of work but personal contribution vague.",
            rubric_3="Clear personal contribution and measurable result.",
            rubric_4="Clear contribution, measured result, and reflection.",
            order_index=1,
        )
        q2 = Question(
            id="Q2",
            prompt="Describe a time you had to meet a tight deadline. What did you do?",
            rubric_1="No real example.",
            rubric_2="Generic actions.",
            rubric_3="Specific actions and outcome.",
            rubric_4="Trade-off made on purpose, outcome, and preventive measures.",
            order_index=2,
        )
        session.add(q1)
        session.add(q2)
        session.flush()

        candidate = Candidate(
            id="C_TEST_01",
            full_name="Alex River",
            email="alex.river@example.com",
            role_id=role.id,
            access_token="tok_test_alex",
            status="in_progress",
        )
        session.add(candidate)
        session.commit()

        yield session

@pytest.fixture(name="client")
def client_fixture(session: Session) -> Generator[TestClient, None, None]:
    """TestClient overriding get_session to use in-memory SQLite fixture."""
    def get_session_override():
        return session

    app.dependency_overrides[get_session] = get_session_override
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()

@pytest.fixture(autouse=True)
def hr_settings(monkeypatch):
    monkeypatch.setattr(settings, "HR_PASSWORD", "test-password")
    monkeypatch.setattr(settings, "HR_TOKEN_SECRET", "test-secret")

@pytest.fixture(name="hr_client")
def hr_client_fixture(client: TestClient) -> TestClient:
    """Client signed in as an HR reviewer."""
    response = client.post(
        "/api/v1/hr/login",
        json={"email": "reviewer@example.com", "password": "test-password"},
    )
    client.headers["Authorization"] = f"Bearer {response.json()['token']}"
    return client

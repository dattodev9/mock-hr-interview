from fastapi.testclient import TestClient
from sqlmodel import Session
from backend.app.models import Answer, ScoringJob

def test_get_roles(client: TestClient):
    """HR lists roles and candidate volume."""
    response = client.get("/api/v1/hr/roles")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["title"] == "Backend Engineer"

def test_get_candidates_for_role(client: TestClient):
    """HR filters candidates by role."""
    response = client.get("/api/v1/hr/candidates?role_id=role_backend_test")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == "C_TEST_01"
    assert data[0]["full_name"] == "Alex River"

def test_hr_score_override_success(client: TestClient, session: Session):
    """HR overrides an AI suggested score with a valid reason."""
    # Seed an answer with a scoring job
    ans = Answer(
        id="A_HR_OVERRIDE_TEST",
        candidate_id="C_TEST_01",
        question_id="Q1",
        input_type="text",
        text_content="My answer text",
    )
    session.add(ans)
    session.flush()

    job = ScoringJob(
        answer_id=ans.id,
        status="scored",
        suggested_score=2,
        suggested_reason="Candidate provided vague details.",
    )
    session.add(job)
    session.commit()

    override_payload = {
        "override_score": 3,
        "reason": "Candidate provided solid supplementary context during follow-up.",
    }
    headers = {"X-HR-User": "lan.pham@mockhr.ai"}
    response = client.post(
        f"/api/v1/hr/answers/{ans.id}/override",
        json=override_payload,
        headers=headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["effective_score"] == 3
    assert data["overridden_by"] == "lan.pham@mockhr.ai"

def test_hr_score_override_rejects_short_reason(client: TestClient, session: Session):
    """HR override rejects reason under 10 characters with 422."""
    ans = Answer(
        id="A_HR_SHORT_REASON",
        candidate_id="C_TEST_01",
        question_id="Q2",
        input_type="text",
        text_content="My answer",
    )
    session.add(ans)
    session.commit()

    bad_payload = {
        "override_score": 4,
        "reason": "good",  # under 10 chars
    }
    response = client.post(f"/api/v1/hr/answers/{ans.id}/override", json=bad_payload)
    assert response.status_code == 422

def test_hr_retry_failed_job(client: TestClient, session: Session):
    """HR can retry a failed scoring job."""
    ans = Answer(
        id="A_HR_RETRY",
        candidate_id="C_TEST_01",
        question_id="Q2",
        input_type="text",
        text_content="My answer",
    )
    session.add(ans)
    session.flush()

    failed_job = ScoringJob(
        id="job_failed_01",
        answer_id=ans.id,
        status="failed",
        error_message="Gemini API timed out after 15s",
    )
    session.add(failed_job)
    session.commit()

    response = client.post(f"/api/v1/hr/scoring-jobs/{failed_job.id}/retry")
    assert response.status_code in (200, 202)
    data = response.json()
    assert data["status"] == "queued"

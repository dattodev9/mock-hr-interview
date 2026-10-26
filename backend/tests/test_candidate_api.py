import io
from fastapi.testclient import TestClient

def test_get_interview_session_valid_token(client: TestClient):
    """Test candidate opening interview from personal token link."""
    response = client.get("/api/v1/interview/tok_test_alex")
    assert response.status_code == 200
    data = response.json()
    assert data["candidate"]["id"] == "C_TEST_01"
    assert data["candidate"]["full_name"] == "Alex River"
    assert data["candidate"]["role_title"] == "Backend Engineer"
    assert data["current_question"]["id"] == "Q1"
    assert data["current_question"]["order_index"] == 1
    assert data["is_completed"] is False
    assert data["answered_question_ids"] == []

    # HARD SECURITY INVARIANT: Candidate must NEVER receive scores, grades, or rubrics
    assert "score" not in data
    assert "grades" not in data
    assert "rubric_1" not in data["current_question"]
    assert "rubrics" not in data["current_question"]

def test_get_interview_session_invalid_token(client: TestClient):
    """Invalid token returns 404 Not Found."""
    response = client.get("/api/v1/interview/non_existent_token")
    assert response.status_code == 404

def test_submit_answer_text_success_and_progression(client: TestClient):
    """Submitting answer for Q1 confirms receipt and advances to Q2."""
    payload = {
        "question_id": "Q1",
        "text_content": "I built an idempotency key middleware that prevented duplicate charges.",
        "duration_seconds": 65,
    }
    response = client.post("/api/v1/interview/tok_test_alex/answers", json=payload)
    assert response.status_code in (200, 202)
    data = response.json()
    assert data["status"] == "received"
    assert data["question_id"] == "Q1"
    assert data["next_question_id"] == "Q2"
    assert data["is_completed"] is False

    # Check session state again: current question should now be Q2
    res_session = client.get("/api/v1/interview/tok_test_alex")
    assert res_session.status_code == 200
    session_data = res_session.json()
    assert session_data["current_question"]["id"] == "Q2"
    assert "Q1" in session_data["answered_question_ids"]

def test_submit_answer_idempotency_double_click(client: TestClient):
    """Submitting the same question twice does not create duplicate active records or crash."""
    payload = {
        "question_id": "Q1",
        "text_content": "First submission attempt",
        "duration_seconds": 30,
    }
    res1 = client.post("/api/v1/interview/tok_test_alex/answers", json=payload)
    assert res1.status_code in (200, 202)

    # Re-submit for Q1 (double click or re-recording)
    payload_retry = {
        "question_id": "Q1",
        "text_content": "Second refined submission attempt",
        "duration_seconds": 45,
    }
    res2 = client.post("/api/v1/interview/tok_test_alex/answers", json=payload_retry)
    assert res2.status_code in (200, 202)
    assert res2.json()["status"] == "received"

def test_submit_audio_file(client: TestClient):
    """Candidate uploads an audio file recording."""
    fake_audio = io.BytesIO(b"fake audio byte stream data for m4a")
    files = {"audio_file": ("answer_recording.m4a", fake_audio, "audio/m4a")}
    data = {"question_id": "Q2", "duration_seconds": 40}

    response = client.post(
        "/api/v1/interview/tok_test_alex/answers",
        data=data,
        files=files,
    )
    assert response.status_code in (200, 202)
    res_data = response.json()
    assert res_data["status"] == "received"
    assert res_data["question_id"] == "Q2"

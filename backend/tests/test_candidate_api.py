from django.core.files.uploadedfile import SimpleUploadedFile

from interview.models import Answer

SESSION = "/api/v1/interview/tok_test_alex"
ANSWERS = SESSION + "/answers"


def test_session_shows_first_question_without_scores_or_rubrics(client):
    data = client.get(SESSION).json()
    assert data["current_question"]["id"] == "Q1"
    assert data["is_completed"] is False
    assert "rubric" not in str(data) and "score" not in str(data)


def test_invalid_token_is_404(client):
    assert client.get("/api/v1/interview/nope").status_code == 404


def test_answer_advances_to_next_question(client):
    response = client.post(ANSWERS, {"question_id": "Q1", "text_content": "I did it."}, format="json")
    assert response.status_code == 202
    assert response.json()["next_question_id"] == "Q2"
    assert client.get(SESSION).json()["current_question"]["id"] == "Q2"


def test_resubmitting_updates_the_same_answer(client):
    for text in ("first", "second"):
        client.post(ANSWERS, {"question_id": "Q1", "text_content": text}, format="json")
    answer = Answer.objects.get()
    assert (answer.text_content, answer.version) == ("second", 2)


def test_audio_upload_ignores_client_file_name(client):
    upload = SimpleUploadedFile("../../evil name.m4a", b"audio", "audio/m4a")
    response = client.post(ANSWERS, {"question_id": "Q2", "audio_file": upload}, format="multipart")
    assert response.status_code == 202
    assert Answer.objects.get().audio_path.startswith("audio/C_TEST_01_")


def test_other_file_types_are_rejected(client):
    upload = SimpleUploadedFile("x.html", b"<script>", "text/html")
    response = client.post(ANSWERS, {"question_id": "Q1", "audio_file": upload}, format="multipart")
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)


def test_scoring_is_queued_after_commit(client, monkeypatch, django_capture_on_commit_callbacks):
    submitted = []
    monkeypatch.setattr("interview.services.scorer._executor.submit", lambda fn, arg: submitted.append(arg))
    with django_capture_on_commit_callbacks(execute=True):
        client.post(ANSWERS, {"question_id": "Q1", "text_content": "hello there"}, format="json")
    assert submitted == [Answer.objects.get().id]

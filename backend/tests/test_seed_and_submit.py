from django.core.management import call_command
from django.db import IntegrityError

from interview import views_candidate
from interview.models import Answer, ScoringJob


def test_seeded_answers_come_with_sample_scores(db, settings, tmp_path):
    settings.UPLOAD_DIR = tmp_path
    call_command("seed", verbosity=0)
    call_command("seed", verbosity=0)
    assert not ScoringJob.objects.filter(status="queued").exists()
    assert ScoringJob.objects.get(answer_id="A003").suggested_score == 4


def test_parallel_submit_is_retried(client, monkeypatch):
    real, calls = views_candidate._store_answer, []

    def flaky(*args):
        calls.append(1)
        if len(calls) == 1:
            raise IntegrityError("duplicate")
        return real(*args)

    monkeypatch.setattr(views_candidate, "_store_answer", flaky)
    res = client.post("/api/v1/interview/tok_test_alex/answers",
                      {"question_id": "Q1", "text_content": "A real answer here"}, format="json")
    assert res.status_code == 202
    assert Answer.objects.count() == 1

from interview.models import ScoringJob


def test_roles_and_counts(hr_client, make_answer):
    make_answer(status="scored", suggested_score=3)
    make_answer("Q2", status="failed")
    role = hr_client.get("/api/v1/hr/roles").json()[0]
    assert (role["total_candidates"], role["completed_scoring"], role["pending_scoring"]) == (1, 1, 1)


def test_candidates_filtered_by_role(hr_client):
    data = hr_client.get("/api/v1/hr/candidates?role_id=role_backend_test").json()
    assert [c["id"] for c in data] == ["C_TEST_01"]
    assert hr_client.get("/api/v1/hr/candidates?role_id=other").json() == []


def test_override_becomes_effective_score(hr_client, make_answer):
    answer = make_answer(status="scored", suggested_score=2)
    response = hr_client.post(f"/api/v1/hr/answers/{answer.id}/override",
                              {"override_score": 3, "reason": "Solid follow-up context."}, format="json")
    assert response.json()["overridden_by"] == "reviewer@example.com"
    detail = hr_client.get("/api/v1/hr/candidates/C_TEST_01").json()
    assert detail["answers"][0]["effective_score"] == 3
    assert detail["average_score"] == 3


def test_override_needs_a_real_reason(hr_client, make_answer):
    answer = make_answer()
    response = hr_client.post(f"/api/v1/hr/answers/{answer.id}/override",
                              {"override_score": 4, "reason": "good"}, format="json")
    assert response.status_code == 422
    assert "reason" in response.json()["detail"]


def test_retry_requeues_a_failed_job(hr_client, make_answer):
    answer = make_answer(status="failed", error_message="timed out")
    response = hr_client.post(f"/api/v1/hr/scoring-jobs/{answer.scoring_job.id}/retry")
    assert response.status_code == 202
    assert ScoringJob.objects.get().status == "queued"


def test_hr_can_download_a_recording(hr_client, make_answer, settings):
    answer = make_answer()
    (settings.UPLOAD_DIR / "a.m4a").write_bytes(b"audio")
    answer.audio_path = "a.m4a"
    answer.save()
    response = hr_client.get(f"/api/v1/hr/answers/{answer.id}/audio")
    assert b"".join(response.streaming_content) == b"audio"

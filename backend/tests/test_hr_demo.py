def demo_headers(client):
    token = client.post("/api/v1/hr/demo-login").json()["token"]
    return {"HTTP_AUTHORIZATION": f"Bearer {token}"}


def test_demo_viewer_can_read_without_a_password(client, settings):
    settings.HR_PASSWORD = ""
    assert client.get("/api/v1/hr/candidates", **demo_headers(client)).status_code == 200


def test_demo_viewer_cannot_write(client, make_answer):
    make_answer(status="failed")
    headers = demo_headers(client)
    res = client.post("/api/v1/hr/answers/A_Q1/override", {"override_score": 4, "reason": "x" * 30},
                      format="json", **headers)
    assert res.status_code == 403


def test_demo_can_be_switched_off(client, settings):
    headers = demo_headers(client)
    settings.HR_DEMO_ENABLED = False
    assert client.post("/api/v1/hr/demo-login").status_code == 404
    assert client.get("/api/v1/hr/roles", **headers).status_code == 401

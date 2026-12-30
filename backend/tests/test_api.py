"""API tests: sign up, solving, history, graph, sharing, analytics and who-can-see-what."""
from tests.conftest import make_student

QUESTION = "x^3 - 4x + 1"


def step(client, auth, text, attempt_id=None, problem="custom"):
    body = {"step": text, "question": QUESTION, "attempt_id": attempt_id, "active_seconds": 30}
    return client.post("/problems/0/check-step", json=body, headers=auth)


def answer(client, auth, text, attempt_id):
    return client.post("/problems/0/check-answer", headers=auth,
                       json={"answer": text, "question": QUESTION, "attempt_id": attempt_id, "active_seconds": 60})


def test_private_routes_need_a_login(client):
    assert client.get("/attempts").status_code in (401, 403)
    assert client.get("/analytics/summary").status_code in (401, 403)


def test_signup_then_dashboard_is_empty(client, auth):
    assert client.get("/dashboard/summary", headers=auth).json()["has_data"] is False


def test_first_error_then_repeat_is_propagated(client, auth):
    first = step(client, auth, "3x^2 + 4").json()
    assert first["outcome"] == "incorrect" and first["first_error"] is True
    second = step(client, auth, "4 + 3x^2", first["attempt_id"]).json()
    assert second["outcome"] == "incorrect"
    assert second["first_error"] is False and second["error_relation"] == "propagated_error"


def test_wrong_step_after_recovering_is_independent(client, auth):
    a = step(client, auth, "3x^2 + 4").json()["attempt_id"]
    assert step(client, auth, "3x^2 - 4", a).json()["outcome"] == "correct"
    third = step(client, auth, "3x^2 - 5", a).json()
    assert third["error_relation"] == "independent_error"


def test_unreadable_input_is_rejected_and_not_saved(client, auth):
    r = step(client, auth, "3x^^^")
    assert r.status_code == 400
    assert client.get("/attempts", headers=auth).json() == []


def test_solving_finishes_the_attempt_and_history_shows_dependencies(client, auth):
    a = step(client, auth, "d/dx(x^3) - d/dx(4x) + d/dx(1)").json()
    assert a["outcome"] == "incomplete"
    attempt_id = a["attempt_id"]
    step(client, auth, "3x^2 - 4", attempt_id)
    done = answer(client, auth, "3x^2 - 4", attempt_id).json()
    assert done["outcome"] == "correct" and done["attempt_status"] == "solved"

    detail = client.get(f"/attempts/{attempt_id}", headers=auth).json()
    assert detail["status"] == "solved" and detail["first_error_position"] is None
    assert [s["position"] for s in detail["steps"]] == [1, 2, 3]
    assert detail["steps"][0]["link_type"] == "start"
    assert detail["steps"][1]["depends_on"] == [1]
    assert detail["correct_answer_latex"]


def test_finished_attempt_cannot_get_more_steps(client, auth):
    a = step(client, auth, "3x^2 - 4").json()["attempt_id"]
    answer(client, auth, "3x^2 - 4", a)
    assert step(client, auth, "3x^2", a).status_code == 409


def test_graph_only_after_the_question_is_finished(client, auth):
    a = step(client, auth, "3x^2 + 4").json()["attempt_id"]
    assert client.get(f"/attempts/{a}/graph", headers=auth).status_code == 409
    client.post(f"/attempts/{a}/give-up", json={"active_seconds": 20}, headers=auth)
    graph = client.get(f"/attempts/{a}/graph", headers=auth)
    assert graph.status_code == 200
    body = graph.json()
    assert len(body["x"]) == len(body["f"]) == len(body["df"])


def test_students_cannot_see_each_others_attempts(client, auth):
    a = step(client, auth, "3x^2 + 4").json()["attempt_id"]
    other = make_student(client, "b@example.com", "Bilal Ahmed")
    assert client.get(f"/attempts/{a}", headers=other).status_code == 404
    assert client.get(f"/attempts/{a}/graph", headers=other).status_code == 404
    assert client.post(f"/attempts/{a}/share", json={"teacher_email": "t@example.com"}, headers=other).status_code == 404
    assert client.get("/attempts", headers=other).json() == []
    assert step(client, other, "3x^2 - 4", a).status_code == 404


def test_share_sends_and_is_rate_limited(client, auth, monkeypatch):
    sent = []
    monkeypatch.setattr("app.routers.history.send_email", lambda *args, **kw: sent.append((args, kw)) or True)
    a = step(client, auth, "3x^2 + 4").json()["attempt_id"]
    for _ in range(10):
        r = client.post(f"/attempts/{a}/share", json={"teacher_email": "teacher@example.com"}, headers=auth)
        assert r.status_code == 200
    again = client.post(f"/attempts/{a}/share", json={"teacher_email": "teacher@example.com"}, headers=auth)
    assert again.status_code == 429 and "10" in again.json()["detail"]
    assert len(sent) == 10
    assert sent[0][1]["reply_to"] == "a@example.com"
    assert client.get("/attempts", headers=auth).json()[0]["shared"] is True


def test_share_rejects_a_bad_email(client, auth):
    a = step(client, auth, "3x^2 + 4").json()["attempt_id"]
    assert client.post(f"/attempts/{a}/share", json={"teacher_email": "nope"}, headers=auth).status_code == 422


def test_analytics_counts_mistakes_and_warns_about_small_samples(client, auth):
    a = step(client, auth, "3x^2 + 4").json()["attempt_id"]
    step(client, auth, "3x^2 - 4", a)
    data = client.get("/analytics/summary", headers=auth).json()
    assert data["attempts_counted"] == 1 and data["steps_checked"] == 2 and data["mistakes_counted"] == 1
    assert data["insufficient_evidence"] is True


def test_analytics_does_not_count_a_repeated_wrong_value_again(client, auth):
    a = step(client, auth, "3x^2 + 4").json()["attempt_id"]
    step(client, auth, "4 + 3x^2", a)
    data = client.get("/analytics/summary", headers=auth).json()
    assert data["steps_checked"] == 2 and data["mistakes_counted"] == 1 and data["carried_forward_steps"] == 1
    assert sum(e["count"] for e in data["common_errors"]) <= 1


def test_question_preview_gives_an_example_and_rejects_bad_input(client, auth):
    ok = client.post("/questions/preview", json={"question": "x^2 sin(x)"}, headers=auth)
    assert ok.status_code == 200 and ok.json()["example"]["trace"]
    assert "product" in ok.json()["example"]["rules"]
    assert client.post("/questions/preview", json={"question": ""}, headers=auth).status_code == 400
    assert client.post("/questions/preview", json={"question": "__import__('os')"}, headers=auth).status_code == 400


def test_share_reports_a_failed_send(client, auth, monkeypatch):
    monkeypatch.setattr("app.routers.history.send_email", lambda *args, **kw: False)
    a = step(client, auth, "3x^2 + 4").json()["attempt_id"]
    r = client.post(f"/attempts/{a}/share", json={"teacher_email": "teacher@example.com"}, headers=auth)
    assert r.status_code == 502
    assert client.get("/attempts", headers=auth).json()[0]["shared"] is False


def test_finished_share_has_html_and_png_graph(client, auth, monkeypatch):
    sent = []
    monkeypatch.setattr("app.routers.history.send_email", lambda *args, **kw: sent.append(kw) or True)
    a = step(client, auth, "3x^2 + 4").json()["attempt_id"]
    answer(client, auth, "3x^2 - 4", a)
    client.post(f"/attempts/{a}/share", json={"teacher_email": "t@example.com", "note": "<b>hi</b>"}, headers=auth)
    kw = sent[0]
    assert kw["inline_images"]["graph"][1][:8] == b"\x89PNG\r\n\x1a\n"
    assert "cid:graph" in kw["html"] and "&lt;b&gt;hi&lt;/b&gt;" in kw["html"]


def test_history_has_progress_numbers_and_step_times(client, auth):
    a = step(client, auth, "3x^2 - 4").json()["attempt_id"]
    step(client, auth, "3x^2 + 4", a)
    answer(client, auth, "3x^2 - 4", a)
    row = client.get("/attempts", headers=auth).json()[0]
    assert (row["correct_steps"], row["incorrect_steps"]) == (1, 1) and row["finished_at"]
    assert [(p["kind"], p["outcome"]) for p in row["path"]] == [
        ("step", "correct"), ("step", "incorrect"), ("final_answer", "correct")]
    detail = client.get(f"/attempts/{a}", headers=auth).json()
    assert all(s["seconds_from_start"] is not None for s in detail["steps"])


def test_an_active_session_gets_a_fresh_token(client, auth):
    import time

    import jwt

    from app.core.config import JWT_SECRET
    payload = jwt.decode(auth["Authorization"].split()[1], JWT_SECRET, algorithms=["HS256"])
    assert "X-Session-Token" not in client.get("/me", headers=auth).headers
    older = jwt.encode({**payload, "iat": int(time.time()) - 120}, JWT_SECRET, algorithm="HS256")
    renewed = client.get("/me", headers={"Authorization": f"Bearer {older}"}).headers["X-Session-Token"]
    assert jwt.decode(renewed, JWT_SECRET, algorithms=["HS256"])["exp"] > payload["exp"] - 1
    assert client.get("/me", headers={"Authorization": f"Bearer {renewed}"}).status_code == 200


def test_delete_account_needs_password_and_confirmation(client, auth):
    bad = client.post("/me/delete", json={"password": "wrong-pass1", "confirm": "DELETE"}, headers=auth)
    assert bad.status_code == 400 and "Password" in bad.json()["detail"]
    unconfirmed = client.post("/me/delete", json={"password": "Str0ng!Pass1", "confirm": "yes"}, headers=auth)
    assert unconfirmed.status_code == 400 and "DELETE" in unconfirmed.json()["detail"]
    assert client.get("/me", headers=auth).status_code == 200


def test_delete_account_removes_the_student_and_their_records(client, auth, monkeypatch):
    monkeypatch.setattr("app.routers.history.send_email", lambda *args, **kw: True)
    other = make_student(client, email="b@example.com", name="Bilal Ahmed")
    mine = step(client, auth, "3x^2 + 4").json()["attempt_id"]
    client.post(f"/attempts/{mine}/share", json={"teacher_email": "teacher@example.com"}, headers=auth)
    theirs = step(client, other, "3x^2 + 4").json()["attempt_id"]

    r = client.post("/me/delete", json={"password": "Str0ng!Pass1", "confirm": "delete"}, headers=auth)
    assert r.status_code == 204
    assert client.get("/me", headers=auth).status_code == 401
    login = client.post("/auth/login", json={"email": "a@example.com", "password": "Str0ng!Pass1"})
    assert login.status_code == 401
    assert client.get(f"/attempts/{theirs}", headers=other).status_code == 200
    assert len(client.get("/attempts", headers=other).json()) == 1


def bank_step(client, auth, problem_id, text, attempt_id=None):
    body = {"step": text, "attempt_id": attempt_id, "active_seconds": 30}
    return client.post(f"/problems/{problem_id}/check-step", json=body, headers=auth)


def test_unfinished_attempt_can_be_continued_later(client, auth):
    first = step(client, auth, "d/dx(x^3) - d/dx(4x) + d/dx(1)").json()
    attempt_id = first["attempt_id"]
    listed = client.get("/attempts", headers=auth).json()[0]
    assert listed["status"] == "in_progress" and listed["step_count"] == 1
    assert client.post("/questions/preview", json={"question": listed["question_text"]}, headers=auth).status_code == 200

    body = {"step": "3x^2 - 4", "question": listed["question_text"], "attempt_id": attempt_id, "active_seconds": 90}
    later = client.post("/problems/0/check-step", json=body, headers=auth)
    assert later.status_code == 200 and later.json()["attempt_id"] == attempt_id
    detail = client.get(f"/attempts/{attempt_id}", headers=auth).json()
    assert [s["position"] for s in detail["steps"]] == [1, 2] and detail["correct_answer_latex"] is None


def test_history_search_and_filters(client, auth):
    own = step(client, auth, "3x^2 - 4").json()["attempt_id"]
    answer(client, auth, "3x^2 - 4", own)
    bank = bank_step(client, auth, 1, "0").json()["attempt_id"]

    def ids(**params):
        r = client.get("/attempts", params=params, headers=auth)
        assert r.status_code == 200, r.text
        return [a["id"] for a in r.json()]

    assert ids() == [bank, own]
    assert ids(status="solved") == [own]
    assert ids(status="in_progress") == [bank]
    assert ids(topic="Basic rules") == [bank]
    assert ids(topic="My question") == [own]
    assert ids(q="X^3 -4x") == [own]
    assert ids(q="no such problem") == []
    assert ids(date_from="2000-01-01", date_to="2000-12-31") == []
    assert set(ids(date_from="2000-01-01")) == {bank, own}
    assert client.get("/attempts", params={"status": "lost"}, headers=auth).status_code == 422

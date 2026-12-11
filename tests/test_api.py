"""API tests: every route, with Gemini replaced by a fake so tests are fast and deterministic."""
import pytest
import main


# ---------- health / misc ----------
def test_test_db_reports_in_memory(client):
    r = client.get("/test-db")
    assert r.status_code == 200
    assert r.json() == {"db_status": "connected", "mode": "in-memory"}


def test_root_serves_the_html_page(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]


def test_cors_preflight_allows_any_origin(client):
    r = client.options(
        "/ai/summarize",
        headers={"Origin": "http://example.com", "Access-Control-Request-Method": "POST"},
    )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "*"


# ---------- /ai/summarize ----------
def test_summarize_success(client, monkeypatch):
    monkeypatch.setattr(main, "summarize_text", lambda text: "a short summary")
    r = client.post("/ai/summarize", json={"text": "some long email"})
    assert r.status_code == 200
    assert r.json() == {"summary": "a short summary"}


@pytest.mark.parametrize("bad_text", ["", "   ", "\n\t"])
def test_summarize_rejects_blank_text_with_400(client, bad_text):
    r = client.post("/ai/summarize", json={"text": bad_text})
    assert r.status_code == 400
    assert r.json()["detail"] == "Text cannot be empty"


@pytest.mark.parametrize("payload", [{}, {"text": ["a"]}, {"text": None}])
def test_summarize_rejects_malformed_body_with_422(client, payload):
    assert client.post("/ai/summarize", json=payload).status_code == 422


def test_summarize_returns_502_when_gemini_fails(client, monkeypatch):
    def boom(text):
        raise RuntimeError("404 NOT_FOUND model is no longer available")
    monkeypatch.setattr(main, "summarize_text", boom)
    r = client.post("/ai/summarize", json={"text": "hello"})
    assert r.status_code == 502
    assert "Gemini API error" in r.json()["detail"]


# ---------- /ai/extract-tasks ----------
def test_extract_tasks_success(client, monkeypatch):
    monkeypatch.setattr(main, "extract_tasks", lambda text: ["Buy milk", "Call mom"])
    r = client.post("/ai/extract-tasks", json={"text": "buy milk, call mom"})
    assert r.status_code == 200
    assert r.json() == {"tasks": ["Buy milk", "Call mom"]}


def test_extract_tasks_blank_is_400(client):
    assert client.post("/ai/extract-tasks", json={"text": "  "}).status_code == 400


def test_extract_tasks_gemini_failure_is_502(client, monkeypatch):
    monkeypatch.setattr(main, "extract_tasks", lambda t: (_ for _ in ()).throw(TimeoutError("slow")))
    assert client.post("/ai/extract-tasks", json={"text": "x"}).status_code == 502


# ---------- /ai/plan-day ----------
def test_plan_day_success(client, monkeypatch):
    monkeypatch.setattr(main, "plan_day", lambda tasks: "9:00 - " + tasks[0])
    r = client.post("/ai/plan-day", json={"tasks": ["Workout", "Study"]})
    assert r.status_code == 200
    assert r.json() == {"plan": "9:00 - Workout"}


def test_plan_day_empty_list_is_400(client):
    r = client.post("/ai/plan-day", json={"tasks": []})
    assert r.status_code == 400


@pytest.mark.parametrize("payload", [{}, {"tasks": "not a list"}, {"tasks": [1, 2]}])
def test_plan_day_malformed_is_422(client, payload):
    assert client.post("/ai/plan-day", json=payload).status_code == 422


# ---------- task store ----------
def test_add_and_get_tasks_accumulate(client):
    assert client.get("/get-tasks").json() == {"tasks": []}
    assert client.post("/add-task", json={"task": "A"}).json()["total_tasks"] == 1
    assert client.post("/add-task", json={"task": "B"}).json()["total_tasks"] == 2
    assert client.get("/get-tasks").json() == {"tasks": ["A", "B"]}


def test_add_task_requires_task_field(client):
    assert client.post("/add-task", json={}).status_code == 422


def test_task_store_is_isolated_between_tests(client):
    # relies on the autouse fixture: if isolation broke, tasks from the test above would leak here
    assert client.get("/get-tasks").json() == {"tasks": []}

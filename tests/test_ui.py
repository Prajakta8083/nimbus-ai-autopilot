"""Browser tests (Playwright + Page Object). Uses web-first assertions: expect() retries until it
passes or times out, so there are NO fixed sleeps (fixed sleeps are the #1 cause of flaky UI tests)."""
import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.e2e


def test_page_loads_and_reports_backend_connected(app):
    expect(app.page).to_have_title("Nimbus AI AutoPilot")
    expect(app.status_text).to_have_text("Backend connected")
    expect(app.status_dot).to_have_class("dot online")


@pytest.mark.parametrize("tab,panel", [("Summarize", "summarize"), ("Extract Tasks", "extract"), ("Plan Day", "plan")])
def test_tab_switching_shows_only_that_panel(app, tab, panel):
    app.open_tab(tab)
    for key in ("summarize", "extract", "plan"):
        if key == panel:
            expect(app.panel(key)).to_be_visible()
        else:
            expect(app.panel(key)).to_be_hidden()


# ---------- summarize ----------
def test_summarize_happy_path(app):
    app.summarize("Please review the budget before Friday")
    expect(app.result("summarize")).to_have_text("SUMMARY: Please review the budget before Friday")
    expect(app.result("summarize")).not_to_have_class("result show error")


def test_summarize_empty_input_is_blocked_in_the_browser(app, page):
    api_calls = []
    page.on("request", lambda r: api_calls.append(r.url) if "/ai/summarize" in r.url else None)
    app.action_button("summarize").click()
    expect(app.result("summarize")).to_have_text("Please paste some text first.")
    expect(app.result("summarize")).to_have_class("result show error")
    assert api_calls == [], "no request should be sent for empty input"


def test_summarize_shows_backend_error_message(app):
    app.summarize("FAIL please")
    expect(app.result("summarize")).to_have_text("Error: Gemini API error: simulated outage")
    expect(app.result("summarize")).to_have_class("result show error")


def test_summarize_shows_loading_state_then_recovers(app):
    app.summarize("SLOW request")
    button = app.action_button("summarize")
    expect(button).to_be_disabled()
    expect(button).to_have_text("Working…")
    expect(app.result("summarize")).to_contain_text("SUMMARY:", timeout=5000)
    expect(button).to_be_enabled()
    expect(button).to_have_text("Summarize")


def test_summarize_handles_network_failure(app, page):
    page.route("**/ai/summarize", lambda route: route.abort())
    app.summarize("hello")
    expect(app.result("summarize")).to_contain_text("Error:")
    expect(app.action_button("summarize")).to_be_enabled()


def test_model_output_is_rendered_as_text_not_html(app, page):
    """Security: the page must not execute HTML returned by the API (XSS)."""
    app.summarize("XSS")
    expect(app.result("summarize")).to_contain_text("<img src=x")
    assert page.evaluate("window.__xss") is None


# ---------- extract tasks ----------
def test_extract_tasks_shows_bullets(app):
    app.extract("buy milk and call mom")
    expect(app.result("extract")).to_have_text("• Buy milk\n• Call mom")


def test_extract_tasks_error_path(app):
    app.extract("FAIL")
    expect(app.result("extract")).to_contain_text("Error: Gemini API error")


# ---------- plan day ----------
def test_plan_day_happy_path(app):
    app.plan(["Workout", "Study"])
    expect(app.result("plan")).to_have_text("PLAN: Workout | Study")


def test_plan_day_with_no_tasks_is_blocked(app):
    app.open_tab("Plan Day")
    app.action_button("plan").click()
    expect(app.result("plan")).to_have_text("Add at least one task first.")


def test_add_and_remove_task_rows(app):
    app.open_tab("Plan Day")
    expect(app.task_inputs).to_have_count(1)
    app.add_task_row()
    app.add_task_row()
    expect(app.task_inputs).to_have_count(3)
    app.remove_task_row(0)
    expect(app.task_inputs).to_have_count(2)


def test_last_task_row_cannot_be_removed(app):
    app.open_tab("Plan Day")
    app.remove_task_row(0)
    expect(app.task_inputs).to_have_count(1)


# ---------- known gaps (documented, not hidden) ----------
@pytest.mark.xfail(strict=True, reason="KNOWN BUG: footer 'Backend expected at' label is blank because BACKEND_URL is an empty string")
def test_footer_shows_a_backend_address(app):
    expect(app.footer_label).not_to_be_empty(timeout=1000)


# ---------- the real production error: server sends back an empty / non-JSON body ----------
def test_empty_server_response_shows_readable_error_on_plan_day(app, page):
    """Reproduces 'Failed to execute json on Response: Unexpected end of JSON input'."""
    page.route("**/ai/plan-day", lambda route: route.fulfill(status=504, body=""))
    app.plan(["Study"])
    expect(app.result("plan")).to_contain_text("HTTP 504")
    expect(app.result("plan")).not_to_contain_text("Unexpected end of JSON")


def test_html_error_page_shows_readable_error(app, page):
    page.route("**/ai/summarize", lambda route: route.fulfill(
        status=500, content_type="text/html", body="<html>Internal Server Error</html>"))
    app.summarize("hello")
    expect(app.result("summarize")).to_contain_text("HTTP 500")
    expect(app.result("summarize")).not_to_contain_text("Unexpected token")

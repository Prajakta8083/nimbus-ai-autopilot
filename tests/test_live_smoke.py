"""LIVE tests: talk to the real Gemini API. Skipped by default.

Run with:   RUN_LIVE=1 GEMINI_API_KEY=your_key pytest -m live -v
These are the tests that would have caught the retired 'gemini-2.0-flash' model:
every mocked test passes while production is down, only a live call tells the truth.
"""
import os
import pytest

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        os.environ.get("RUN_LIVE") != "1" or not os.environ.get("GEMINI_API_KEY", "").strip()
        or os.environ.get("GEMINI_API_KEY") == "test-key-not-real",
        reason="set RUN_LIVE=1 and a real GEMINI_API_KEY to run live tests",
    ),
]


def test_configured_model_is_still_offered_by_google():
    import ai_service
    names = [m.name for m in ai_service.client.models.list()]
    assert any(ai_service.MODEL_NAME in n for n in names), f"{ai_service.MODEL_NAME} not offered; got {names[:5]}"


def test_real_summarize_returns_text():
    import ai_service
    out = ai_service.summarize_text("Meeting moved to Friday 3pm. Bring the budget sheet and the Q3 report.")
    assert isinstance(out, str) and len(out.strip()) > 10

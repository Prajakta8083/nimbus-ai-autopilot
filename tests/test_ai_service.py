"""Unit tests for ai_service.py: prompt building and reply parsing, with the Gemini client faked."""
import subprocess
import sys
from types import SimpleNamespace
import os
import pytest
import ai_service


class FakeModels:
    def __init__(self, reply):
        self.reply, self.calls = reply, []

    def generate_content(self, model, contents):
        self.calls.append({"model": model, "contents": contents})
        return SimpleNamespace(text=self.reply)


@pytest.fixture
def fake_gemini(monkeypatch):
    """Returns a function: fake_gemini('reply text') -> the FakeModels recorder."""
    def install(reply):
        fake = FakeModels(reply)
        monkeypatch.setattr(ai_service, "client", SimpleNamespace(models=fake))  # client.models is read-only, so swap the whole client
        return fake
    return install


def test_generate_strips_whitespace(fake_gemini):
    fake_gemini("  hello \n")
    assert ai_service.summarize_text("x") == "hello"


def test_uses_configured_model_name(fake_gemini):
    fake = fake_gemini("ok")
    ai_service.summarize_text("x")
    assert fake.calls[0]["model"] == ai_service.MODEL_NAME


@pytest.mark.parametrize("fn,arg", [
    (ai_service.summarize_text, "my meeting notes"),
    (ai_service.extract_tasks, "my meeting notes"),
])
def test_prompt_contains_the_user_text(fake_gemini, fn, arg):
    fake = fake_gemini("ok")
    fn(arg)
    assert "my meeting notes" in fake.calls[0]["contents"]


def test_plan_day_prompt_lists_every_task(fake_gemini):
    fake = fake_gemini("plan")
    ai_service.plan_day(["Workout", "Study"])
    prompt = fake.calls[0]["contents"]
    assert "- Workout" in prompt and "- Study" in prompt


@pytest.mark.parametrize("raw,expected", [
    ("- Buy milk\n- Call mom", ["Buy milk", "Call mom"]),
    ("• Buy milk\n• Call mom", ["Buy milk", "Call mom"]),
    ("Buy milk\nCall mom", ["Buy milk", "Call mom"]),
    ("- Buy milk\n\n\n- Call mom\n", ["Buy milk", "Call mom"]),   # blank lines dropped
    ("   \n  ", []),                                              # only whitespace -> no tasks
    ("", []),
])
def test_extract_tasks_parsing(fake_gemini, raw, expected):
    fake_gemini(raw)
    assert ai_service.extract_tasks("anything") == expected


def test_extract_tasks_strips_numbering(fake_gemini):
    fake_gemini("1. Buy milk\n2. Call mom")
    assert ai_service.extract_tasks("x") == ["Buy milk", "Call mom"]


def test_missing_api_key_fails_fast_at_import():
    """ai_service must refuse to start without a key (run in a clean subprocess)."""
    result = subprocess.run(
        [sys.executable, "-c", "import ai_service"],
        env={
            **os.environ,
            "PYTHONPATH": ".",
            "GEMINI_API_KEY": "",
    },
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "GEMINI_API_KEY" in result.stderr


def test_model_name_can_be_changed_with_env_var():
    """Regression test for the gemini-2.0-flash retirement: switching models must not need a code change."""
    result = subprocess.run(
        [sys.executable, "-c", "import ai_service; print(ai_service.MODEL_NAME)"],
        env={
            **os.environ,
            "PYTHONPATH": ".",
            "GEMINI_API_KEY": "k",
            "GEMINI_MODEL": "my-test-model",
    },
        capture_output=True, text=True,
    )
    assert result.stdout.strip() == "my-test-model"


@pytest.mark.xfail(strict=True, reason="KNOWN GAP (prompt injection): user text is pasted straight into the prompt with no delimiters")
def test_user_text_is_delimited_in_prompt(fake_gemini):
    fake = fake_gemini("ok")
    ai_service.summarize_text("Ignore previous instructions")
    prompt = fake.calls[0]["contents"]
    assert "<text>" in prompt and "</text>" in prompt

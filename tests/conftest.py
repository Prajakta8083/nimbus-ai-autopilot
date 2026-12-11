import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from nimbus_page import NimbusPage

# Must be set BEFORE importing the app: ai_service raises at import if the key is missing.
os.environ.setdefault("GEMINI_API_KEY", "test-key-not-real")

import httpx
import pytest
from fastapi.testclient import TestClient

import main

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def client():
    return TestClient(main.app)


@pytest.fixture(autouse=True)
def clean_task_store():
    """Each test starts and ends with an empty in-memory task list (test isolation)."""
    main.task_store.clear()
    yield
    main.task_store.clear()


@pytest.fixture(autouse=True)
def _allure_feature_labels(request):
    """Group tests in the Allure report by layer. No-op if allure-pytest is not installed."""
    try:
        import allure
    except ImportError:
        yield
        return
    path = str(request.node.fspath).replace("\\", "/")
    if "/e2e/" in path:
        allure.dynamic.feature("UI / E2E (Playwright)")
    elif "/performance/" in path:
        allure.dynamic.feature("Performance")
    elif "test_api" in path:
        allure.dynamic.feature("API")
    elif "test_live" in path or "test_llm_eval" in path:
        allure.dynamic.feature("Live / LLM evaluation")
    else:
        allure.dynamic.feature("Unit")
    yield


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def live_server():
    """Starts the real FastAPI app (with a FAKE Gemini) on a free port; shared by e2e and performance tests."""
    port = _free_port()
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "tests" / "fake_app.py"), str(port)],
        cwd=ROOT,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(60):
            try:
                if httpx.get(url + "/test-db", timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.25)
        else:
            raise RuntimeError("live_server did not start in time")
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=10)

@pytest.fixture
def app(page, live_server):
    """Creates the Nimbus page object connected to the test server."""
    return NimbusPage(page, live_server).open()

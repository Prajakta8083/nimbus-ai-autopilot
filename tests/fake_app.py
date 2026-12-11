"""Runs the REAL Nimbus FastAPI app, but swaps the three Gemini-backed functions for fakes.

Magic words in the input control behaviour, so UI tests can trigger each path on demand:
  FAIL -> simulated Gemini outage (HTTP 502)     SLOW -> 1.5 s delay (to see the loading state)
  XSS  -> returns HTML text (to check the page does not execute it)
"""
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("GEMINI_API_KEY", "test-key-not-real")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import uvicorn
import main


def _guard(text):
    if "FAIL" in text:
        raise RuntimeError("simulated outage")
    if "SLOW" in text:
        time.sleep(1.5)


def fake_summarize(text):
    _guard(text)
    if "XSS" in text:
        return '<img src=x onerror="window.__xss=1">'
    return f"SUMMARY: {text[:40]}"


def fake_extract(text):
    _guard(text)
    return ["Buy milk", "Call mom"]


def fake_plan(tasks):
    _guard(" ".join(tasks))
    return "PLAN: " + " | ".join(tasks)


main.summarize_text = fake_summarize
main.extract_tasks = fake_extract
main.plan_day = fake_plan

if __name__ == "__main__":
    uvicorn.run(main.app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning")

"""Health check for a running Nimbus server (local or deployed). Tells you WHICH layer is broken.
Usage:  python tools/smoke_check.py http://127.0.0.1:8000
        python tools/smoke_check.py https://your-app.vercel.app"""
import sys
import time

import httpx

CHECKS = [
    ("GET",  "/test-db",          None),
    ("POST", "/ai/summarize",     {"text": "Meeting moved to Friday 3pm. Bring the budget sheet."}),
    ("POST", "/ai/extract-tasks", {"text": "Buy milk and call mom tomorrow."}),
    ("POST", "/ai/plan-day",      {"tasks": ["Study", "Gym"]}),
]


def diagnose(status, body):
    """Turn a status code + body into a plain-English cause. Most specific rule first."""
    body = body or ""
    low = body.lower()
    if status is None:
        return "CANNOT REACH the server (wrong URL, server not running, or no internet)."
    if status == 200:
        return "OK"
    if "no longer available" in low or ("not_found" in low and "model" in low):
        return "MODEL RETIRED: Google no longer serves this model. Set GEMINI_MODEL (or MODEL_NAME) to a current model."
    if status == 429 or "resource_exhausted" in low or "quota" in low:
        return "GEMINI QUOTA / RATE LIMIT: too many requests for your Google project. Wait, reduce traffic, or raise the quota."
    if "api key" in low or "api_key_invalid" in low or status in (401, 403):
        return "API KEY problem: missing, wrong or blocked. Check GEMINI_API_KEY on the server."
    if not body.strip():
        return (f"EMPTY RESPONSE (HTTP {status}): the server or platform sent nothing back. On Vercel this usually means "
                "the function crashed or timed out. Open Vercel > project > Logs and find this request.")
    if low.lstrip().startswith("<"):
        return f"HTML ERROR PAGE (HTTP {status}) instead of JSON: a platform error page (crash/timeout) or the wrong URL."
    if status == 422:
        return "BAD REQUEST SHAPE (422): the request body does not match what the API expects."
    if status >= 500:
        return f"SERVER ERROR (HTTP {status}): read the body below and the server logs."
    return f"UNEXPECTED RESPONSE (HTTP {status})."


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    base = sys.argv[1].rstrip("/")
    all_ok = True
    with httpx.Client(timeout=60, follow_redirects=True) as client:
        for method, path, payload in CHECKS:
            start = time.perf_counter()
            try:
                r = client.request(method, base + path, json=payload)
                status, body, ctype = r.status_code, r.text, r.headers.get("content-type", "-")
            except httpx.HTTPError as e:
                status, body, ctype = None, str(e), "-"
            secs = time.perf_counter() - start
            verdict = diagnose(status, body)
            all_ok &= verdict == "OK"
            print(f"{method:4} {path:20} status={status}  {secs:5.1f}s  type={ctype.split(';')[0]}")
            print(f"     body: {body[:150]!r}")
            print(f"     => {verdict}\n")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()

"""Load check of the APP ITSELF (routing, validation, JSON, threadpool) with Gemini faked.
It does NOT measure real Gemini latency; that dominates in production and must be measured with a live call."""
import json
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest

pytestmark = pytest.mark.performance

REQUESTS, WORKERS = 200, 20


def _one_call(base_url):
    start = time.perf_counter()
    try:
        r = httpx.post(base_url + "/ai/summarize", json={"text": "hello"}, timeout=10)
        ok = r.status_code == 200
    except httpx.HTTPError:
        ok = False
    return ok, (time.perf_counter() - start) * 1000


def test_200_requests_20_workers_no_errors_and_fast_p95(live_server):
    t0 = time.perf_counter()
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda _: _one_call(live_server), range(REQUESTS)))
    elapsed = time.perf_counter() - t0

    latencies = sorted(ms for _, ms in results)
    errors = sum(1 for ok, _ in results if not ok)
    q = statistics.quantiles(latencies, n=100)
    summary = {
        "requests": REQUESTS, "workers": WORKERS, "errors": errors,
        "p50_ms": round(q[49], 1), "p95_ms": round(q[94], 1), "max_ms": round(latencies[-1], 1),
        "throughput_rps": round(REQUESTS / elapsed, 1),
        "note": "Gemini is faked: this measures app overhead only",
    }
    Path("reports").mkdir(exist_ok=True)
    Path("reports/performance.json").write_text(json.dumps(summary, indent=2))
    print(summary)

    assert errors == 0
    assert summary["p95_ms"] < 1000

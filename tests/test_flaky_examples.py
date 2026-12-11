"""Deliberately flaky tests for practice. Excluded from normal runs (marker flaky_demo).
Run:  python tools/analyze_flakiness.py        (runs them many times and classifies each test)
Each BAD test has a FIXED twin so you can compare cause and cure."""
import random
import threading
import time

import pytest

pytestmark = pytest.mark.flaky_demo


# ---- Cause 1: timing (fixed sleep vs. waiting for the condition) ----
def _slow_flag():
    flag = {"ready": False}
    threading.Timer(random.uniform(0.0, 0.06), lambda: flag.update(ready=True)).start()
    return flag


def test_timing_BAD_fixed_sleep():
    flag = _slow_flag()
    time.sleep(0.03)                      # guesses how long the work takes
    assert flag["ready"]


def test_timing_FIXED_wait_for_condition():
    flag = _slow_flag()
    deadline = time.time() + 2
    while not flag["ready"] and time.time() < deadline:
        time.sleep(0.005)                 # poll until ready, with a timeout
    assert flag["ready"]


# ---- Cause 2: shared state leaking between runs ----
_shared = []


def test_shared_state_BAD():
    _shared.append(1)
    assert len(_shared) == 1              # only true the FIRST time this process runs it


def test_shared_state_FIXED():
    local = []                            # fresh state every run
    local.append(1)
    assert len(local) == 1


# ---- Cause 3: random test data ----
def test_random_data_BAD():
    assert random.random() < 0.8          # fails about 1 run in 5


def test_random_data_FIXED():
    rng = random.Random(42)               # seeded: same data every run
    assert rng.random() < 0.8


# ---- Not flaky: a real, always-failing test (should be reported as a real failure) ----
def test_always_fails_REAL_BUG():
    assert 2 + 2 == 5

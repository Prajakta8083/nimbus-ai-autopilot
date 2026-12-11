"""Run a test folder many times and report which tests are stable, flaky, or consistently failing.
Usage: python tools/analyze_flakiness.py [--runs 10] [--repeat 3] [--target tests/flaky_demo]
Writes reports/flakiness.json"""
import argparse
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.failure_classifier import classify


def normalize(name: str) -> str:
    """pytest-repeat appends [2-3] (repeat 2 of 3); strip it so repeats of one test aggregate together."""
    name = re.sub(r"\[\d+-\d+\]$", "", name)      # test_x[2-3]        -> test_x
    return re.sub(r"-\d+-\d+\]$", "]", name)       # test_x[param-2-3]  -> test_x[param]

def classify_demo_cause(name: str) -> str:
    if "timing_BAD" in name:
        return "timing"
    if "random_data_BAD" in name:
        return "random_data"
    if "shared_state_BAD" in name:
        return "shared_state"
    if "always_fails_REAL_BUG" in name:
        return "incorrect_assertion"
    return "-"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--repeat", type=int, default=3, help="repeat each test N times inside one process")
    ap.add_argument("--target", default="tests/flaky_demo")
    args = ap.parse_args()

    Path("reports").mkdir(exist_ok=True)
    stats = defaultdict(lambda: {"pass": 0, "fail": 0, "messages": []})
    for i in range(args.runs):
        xml = f"reports/flaky_run_{i}.xml"
        subprocess.run([sys.executable, "-m", "pytest", args.target, "-m", "flaky_demo", "-o", "addopts=",
                        "-p", "no:cacheprovider", "-q", f"--count={args.repeat}", f"--junitxml={xml}"],
                       capture_output=True, text=True)
        for case in ET.parse(xml).getroot().iter("testcase"):
            name = normalize(case.get("name"))
            bad = case.find("failure")
            if bad is None:
                stats[name]["pass"] += 1
            else:
                stats[name]["fail"] += 1
                stats[name]["messages"].append(bad.get("message", "") + " " + (bad.text or ""))
        Path(xml).unlink()

    report = {}
    print(f"\n{'test':45} {'pass':>5} {'fail':>5}  verdict")
    for name, s in sorted(stats.items()):
        total = s["pass"] + s["fail"]
        if s["fail"] == 0:
            verdict = "stable"
        elif s["pass"] == 0:
            verdict = "consistently failing (real bug)"
        else:
            verdict = "FLAKY"
        cls = classify(" ".join(s["messages"][:3])) if s["fail"] else "-"
        report[name] = {
            "pass": s["pass"],
            "fail": s["fail"],
            "runs": total,
            "verdict": verdict,
            "failure_class": cls,
            "root_cause": classify_demo_cause(name)
        }
        print(f"{name:45} {s['pass']:>5} {s['fail']:>5}  {verdict}  [{cls}]")
    Path("reports/flakiness.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

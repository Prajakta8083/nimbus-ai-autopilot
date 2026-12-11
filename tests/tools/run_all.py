"""One command to run every default test and produce all reports in ./reports
Usage:  python tools/run_all.py            (add --flaky to also run the flakiness analysis)"""
import shutil
import subprocess
import sys
from pathlib import Path

flaky = "--flaky" in sys.argv
Path("reports").mkdir(exist_ok=True)

cmd = [sys.executable, "-m", "pytest",
       "--html=reports/report.html", "--self-contained-html",
       "--junitxml=reports/junit.xml",
       "--cov=main", "--cov=ai_service", "--cov-report=term-missing", "--cov-report=html:reports/htmlcov",
       "--alluredir=reports/allure-results", "--clean-alluredir",
       "--screenshot=only-on-failure", "--tracing=retain-on-failure", "--output=reports/playwright"]
code = subprocess.call(cmd)

if shutil.which("allure"):
    subprocess.call(["allure", "generate", "reports/allure-results", "-o", "reports/allure-report", "--clean"])
else:
    print("allure CLI not found: install it, then run: allure serve reports/allure-results")

if flaky:
    subprocess.call([sys.executable, "tools/analyze_flakiness.py"])

print("\nReports: reports/report.html | reports/htmlcov/index.html | reports/junit.xml | reports/allure-report/index.html")
sys.exit(code)

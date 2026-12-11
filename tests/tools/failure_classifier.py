"""Rule-based first pass at the four failure classes: product / script / environment / data.
This is the baseline an LLM classifier should be compared against."""
import re

RULES = [
    # Locator problems are test-script problems even though the text contains "TimeoutError", so check them FIRST.
    ("script",      r"waiting for locator|strict mode violation|Target page, context or browser has been closed"),
    ("environment", r"ConnectionError|ConnectionRefused|Connection refused|Max retries|TimeoutError|ReadTimeout|"
                    r"NOT_FOUND|503|Name or service not known|No such file or directory"),
    ("script",      r"NameError|AttributeError|TypeError|fixture '.*' not found|ElementHandle"),
    ("data",        r"KeyError|JSONDecodeError|invalid literal|UnicodeDecodeError|ValidationError"),
    ("product",     r"AssertionError"),
]


def classify(failure_text: str) -> str:
    """Return product | script | environment | data | unclassified. First matching rule wins."""
    for label, pattern in RULES:
        if re.search(pattern, failure_text or ""):
            return label
    return "unclassified"

def classify_demo_cause(name: str) -> str:
    if "timing_BAD" in name:
        return "timing"

    if "random_data_BAD" in name:
        return "random_data"

    if "shared_state_BAD" in name:
        return "shared_state"

    if "always_fails_REAL_BUG" in name:
        return "assertion_bug"

    return "-"

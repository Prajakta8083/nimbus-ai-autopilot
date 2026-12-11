import pytest
from tools.failure_classifier import classify


@pytest.mark.parametrize("text,expected", [
    ("httpx.ConnectError: [Errno 111] Connection refused", "environment"),
    ("google.genai.errors.ClientError: 404 NOT_FOUND model is no longer available", "environment"),
    ("playwright._impl._errors.TimeoutError: waiting for locator('#btn')", "script"),
    ("Error: strict mode violation: locator resolved to 2 elements", "script"),
    ("AttributeError: 'NoneType' object has no attribute 'click'", "script"),
    ("KeyError: 'summary'", "data"),
    ("json.decoder.JSONDecodeError: Expecting value", "data"),
    ("AssertionError: assert 'a' == 'b'", "product"),
    ("something nobody has seen before", "unclassified"),
    ("", "unclassified"),
])
def test_classify(text, expected):
    assert classify(text) == expected


def test_environment_wins_over_product_when_both_match():
    # rule order matters: a connection problem should not be blamed on the product
    assert classify("AssertionError after ConnectionError") == "environment"

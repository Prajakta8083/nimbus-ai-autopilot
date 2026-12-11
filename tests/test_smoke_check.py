import pytest
from tools.smoke_check import diagnose


@pytest.mark.parametrize("status,body,expected", [
    (None, "", "CANNOT REACH"),
    (200, '{"ok":1}', "OK"),
    (502, "Gemini API error: 404 NOT_FOUND ... models/gemini-2.0-flash is no longer available", "MODEL RETIRED"),
    (502, "Gemini API error: 429 RESOURCE_EXHAUSTED", "QUOTA"),
    (429, "", "QUOTA"),
    (502, "API key not valid", "API KEY"),
    (504, "", "EMPTY RESPONSE"),
    (500, "<html>error</html>", "HTML ERROR PAGE"),
    (422, '{"detail":[]}', "BAD REQUEST"),
    (500, '{"detail":"boom"}', "SERVER ERROR"),
])
def test_diagnose(status, body, expected):
    assert expected in diagnose(status, body)

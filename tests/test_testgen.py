from testgen import generate_regression_tests
from app import app


def test_generates_addition_regression_cases():
    result = generate_regression_tests(
        "The addition function returns the wrong sum.",
        "def add(a, b):\n    return a - b\n"
    )
    assert result["test_count"] == 3
    assert result["tests"][0]["test_code"] == "assert add(2, 3) == 5"


def test_includes_zero_case():
    result = generate_regression_tests(
        "Addition is incorrect.",
        "def add(a, b):\n    return a + b\n"
    )
    assert result["tests"][1]["inputs"] == {"a": 0, "b": 5}


def test_includes_negative_number_case():
    result = generate_regression_tests(
        "The sum is wrong.",
        "def sum(a, b):\n    return a + b\n"
    )
    assert result["tests"][2]["expected_behavior"] == 1


def test_general_bug_gets_test_specifications():
    result = generate_regression_tests(
        "The login function rejects valid users.",
        "def login(user):\n    return False\n"
    )
    assert result["test_count"] == 3
    assert result["tests"][0]["test_code"] is None


def test_generated_tests_are_not_claimed_as_executed():
    result = generate_regression_tests(
        "Addition is broken.",
        "def add(a, b):\n    return a - b\n"
    )
    assert result["execution"]["executed"] is False
    assert result["execution"]["result"] == "UNVERIFIED"


def test_regression_tests_api():
    client = app.test_client()
    response = client.post("/regression-tests", json={
        "bug_description": "Addition is broken.",
        "original_code": "def add(a, b):\n    return a - b\n"
    })
    assert response.status_code == 200
    assert response.json["regression_tests"]["test_count"] == 3


def test_regression_tests_api_rejects_missing_code():
    client = app.test_client()
    response = client.post("/regression-tests", json={
        "bug_description": "Addition is broken."
    })
    assert response.status_code == 400

from runner import request_test_execution
from app import app


def test_runner_does_not_execute_submitted_code():
    result = request_test_execution(
        "print('hello')",
        "assert True"
    )
    assert result["executed"] is False
    assert result["status"] == "UNVERIFIED"


def test_runner_fails_closed_without_isolation():
    result = request_test_execution(
        "dangerous_untrusted_code()",
        "assert True"
    )
    assert result["runner"] is None
    assert result["executed"] is False


def test_runner_rejects_empty_source():
    result = request_test_execution("", "assert True")
    assert result["status"] == "UNVERIFIED"
    assert result["executed"] is False


def test_run_tests_api():
    client = app.test_client()
    response = client.post("/run-tests", json={
        "original_code": "def add(a,b): return a+b",
        "test_suite": "assert add(2,3) == 5"
    })

    assert response.status_code == 200
    assert response.json["execution"]["executed"] is False
    assert response.json["verification"]["status"] == "UNVERIFIED"


def test_run_tests_api_rejects_missing_suite():
    client = app.test_client()
    response = client.post("/run-tests", json={
        "original_code": "print('hello')"
    })
    assert response.status_code == 400

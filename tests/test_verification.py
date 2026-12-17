from verification import (
    sha256_text,
    evidence_signature,
    verify_execution_evidence
)
from app import app


SECRET = "test-only-runner-secret"
SOURCE = "def add(a, b): return a + b"
TESTS = "assert add(2, 3) == 5"


def make_evidence(exit_code=0, passed=3, failed=0):
    evidence = {
        "runner_id": "test-runner",
        "source_sha256": sha256_text(SOURCE),
        "test_suite_sha256": sha256_text(TESTS),
        "exit_code": exit_code,
        "tests_run": passed + failed,
        "tests_passed": passed,
        "tests_failed": failed
    }
    evidence["signature"] = evidence_signature(evidence, SECRET)
    return evidence


def test_valid_passing_evidence():
    result = verify_execution_evidence(
        make_evidence(), SECRET, SOURCE, TESTS
    )
    assert result["status"] == "PASS"
    assert result["tests_executed"] is True


def test_valid_failing_evidence():
    result = verify_execution_evidence(
        make_evidence(exit_code=1, passed=2, failed=1),
        SECRET, SOURCE, TESTS
    )
    assert result["status"] == "FAIL"


def test_missing_secret_is_unverified():
    result = verify_execution_evidence(
        make_evidence(), None, SOURCE, TESTS
    )
    assert result["status"] == "UNVERIFIED"


def test_invalid_signature_is_unverified():
    evidence = make_evidence()
    evidence["signature"] = "invalid"
    result = verify_execution_evidence(
        evidence, SECRET, SOURCE, TESTS
    )
    assert result["status"] == "UNVERIFIED"


def test_wrong_source_hash_is_unverified():
    result = verify_execution_evidence(
        make_evidence(), SECRET, "different source", TESTS
    )
    assert result["status"] == "UNVERIFIED"


def test_inconsistent_test_counts_are_unverified():
    evidence = make_evidence()
    evidence["tests_run"] = 10
    evidence["signature"] = evidence_signature(evidence, SECRET)

    result = verify_execution_evidence(
        evidence, SECRET, SOURCE, TESTS
    )
    assert result["status"] == "UNVERIFIED"


def test_no_tests_cannot_pass():
    evidence = make_evidence(passed=0, failed=0)
    result = verify_execution_evidence(
        evidence, SECRET, SOURCE, TESTS
    )
    assert result["status"] == "UNVERIFIED"


def test_verify_api_without_runner_secret(monkeypatch):
    monkeypatch.delenv("PATCHPROOF_RUNNER_SECRET", raising=False)

    client = app.test_client()
    response = client.post("/verify", json={
        "original_code": SOURCE,
        "test_suite": TESTS,
        "evidence": make_evidence()
    })

    assert response.status_code == 200
    assert response.json["verification"]["status"] == "UNVERIFIED"


def test_verify_api_rejects_missing_source():
    client = app.test_client()
    response = client.post("/verify", json={
        "test_suite": TESTS
    })
    assert response.status_code == 400

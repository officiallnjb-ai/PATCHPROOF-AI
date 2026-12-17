import hashlib
import hmac
import json


def sha256_text(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def evidence_signature(evidence, secret):
    payload = {
        key: value
        for key, value in evidence.items()
        if key != "signature"
    }

    canonical = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":")
    ).encode("utf-8")

    return hmac.new(
        secret.encode("utf-8"),
        canonical,
        hashlib.sha256
    ).hexdigest()


def verify_execution_evidence(
    evidence,
    secret,
    original_code,
    test_suite
):
    def unverified(reason):
        return {
            "status": "UNVERIFIED",
            "tests_executed": False,
            "reason": reason
        }

    if not secret:
        return unverified("Trusted execution runner is not configured.")

    if not isinstance(evidence, dict):
        return unverified("Execution evidence is missing or invalid.")

    required = [
        "runner_id",
        "source_sha256",
        "test_suite_sha256",
        "exit_code",
        "tests_run",
        "tests_passed",
        "tests_failed",
        "signature"
    ]

    if any(key not in evidence for key in required):
        return unverified("Execution evidence is incomplete.")

    if not isinstance(evidence["runner_id"], str) or not evidence["runner_id"].strip():
        return unverified("Runner identity is invalid.")

    integer_fields = [
        "exit_code",
        "tests_run",
        "tests_passed",
        "tests_failed"
    ]

    if any(
        type(evidence[key]) is not int
        for key in integer_fields
    ):
        return unverified("Execution counts or exit code are invalid.")

    if evidence["tests_run"] <= 0:
        return unverified("No executed tests were reported.")

    if evidence["tests_passed"] < 0 or evidence["tests_failed"] < 0:
        return unverified("Test counts cannot be negative.")

    if evidence["tests_passed"] + evidence["tests_failed"] != evidence["tests_run"]:
        return unverified("Test counts are inconsistent.")

    expected_source = sha256_text(original_code)
    expected_tests = sha256_text(test_suite)

    if not hmac.compare_digest(
        evidence["source_sha256"], expected_source
    ):
        return unverified("Evidence does not match the submitted source code.")

    if not hmac.compare_digest(
        evidence["test_suite_sha256"], expected_tests
    ):
        return unverified("Evidence does not match the submitted test suite.")

    expected_signature = evidence_signature(evidence, secret)

    if not hmac.compare_digest(
        evidence["signature"], expected_signature
    ):
        return unverified("Execution evidence signature is invalid.")

    if evidence["exit_code"] != 0 or evidence["tests_failed"] > 0:
        return {
            "status": "FAIL",
            "tests_executed": True,
            "tests_run": evidence["tests_run"],
            "tests_passed": evidence["tests_passed"],
            "tests_failed": evidence["tests_failed"],
            "exit_code": evidence["exit_code"],
            "runner_id": evidence["runner_id"],
            "reason": "Trusted execution evidence confirms a failed check."
        }

    if evidence["tests_passed"] != evidence["tests_run"]:
        return unverified("Not all executed tests passed.")

    return {
        "status": "PASS",
        "tests_executed": True,
        "tests_run": evidence["tests_run"],
        "tests_passed": evidence["tests_passed"],
        "tests_failed": 0,
        "exit_code": 0,
        "runner_id": evidence["runner_id"],
        "reason": "All tests passed with valid trusted execution evidence."
    }

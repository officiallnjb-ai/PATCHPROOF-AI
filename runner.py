def request_test_execution(source_code, test_suite):
    """
    Fail-closed execution interface.

    Untrusted code must never execute inside the main API process.
    A separately secured runner will be connected in a later stage.
    """

    if not isinstance(source_code, str) or not source_code.strip():
        return {
            "status": "UNVERIFIED",
            "reason": "Source code is missing or invalid.",
            "executed": False
        }

    if not isinstance(test_suite, str) or not test_suite.strip():
        return {
            "status": "UNVERIFIED",
            "reason": "Test suite is missing or invalid.",
            "executed": False
        }

    return {
        "status": "UNVERIFIED",
        "executed": False,
        "runner": None,
        "reason": (
            "No isolated execution runner is configured. "
            "Submitted code was not executed."
        )
    }

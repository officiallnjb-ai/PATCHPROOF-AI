import os
from flask import Flask, request, jsonify, render_template
from analyzer import analyze_code
from patcher import create_patch
from testgen import generate_regression_tests
from verification import verify_execution_evidence
from runner import request_test_execution
from db import init_db, create_issue, get_issue, list_issues

app = Flask(__name__)
init_db()
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024


@app.get("/")
def home():
    return jsonify({
        "name": "PATCHPROOF AI",
        "message": "Don't just generate code. Prove it works.",
        "status": "running",
        "version": "0.1.0"
    })


@app.get("/dashboard")
def dashboard():
    return render_template("index.html")


@app.get("/health")
def health():
    return jsonify({"status": "healthy"})


@app.errorhandler(413)
def request_too_large(error):
    return jsonify({
        "error": "Request too large",
        "message": "Maximum request size is 100 KB."
    }), 413



@app.post("/analyze")
def analyze():
    from analyzer import analyze_code
    from patcher import propose_known_fix

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required."}), 400

    bug = data.get("bug_description", "")
    code = data.get("code")

    if not isinstance(bug, str):
        return jsonify({"error": "bug_description must be text."}), 400

    if not isinstance(code, str) or not code.strip():
        return jsonify({"error": "code is required."}), 400

    bug = bug.strip()
    code = code.strip()

    if len(bug) > 2000:
        return jsonify({"error": "Bug description exceeds 2000 characters."}), 400

    if len(code) > 50000:
        return jsonify({"error": "Code exceeds 50000 characters."}), 400

    analysis_result = analyze_code(bug, code)
    findings = analysis_result.get("findings", [])
    patch = propose_known_fix(code, findings)

    if patch is None:
        patch = {
            "status": "NOT_GENERATED",
            "proposal": "No sufficiently certain automatic correction was identified.",
            "verified": False,
            "tests_executed": False
        }
        patch_message = "Further investigation is required."
    else:
        patch["automatic"] = True
        patch_message = "A possible correction was proposed. Review it before use."

    return jsonify({
        "project": "PATCHPROOF AI",
        "analysis": {
            "type": "static_heuristic",
            "root_cause": (
                findings[0]["message"] if findings
                else "No known issue pattern was detected."
            ),
            "bug_description": bug or None,
            "code_received": True,
            "code_length": len(code),
            "details": analysis_result
        },
        "patch": patch,
        "patch_message": patch_message,
        "regression_tests": [
            "Test the suspected faulty behaviour.",
            "Test the expected corrected behaviour.",
            "Test relevant edge cases and invalid inputs."
        ],
        "verification": {
            "status": "UNVERIFIED",
            "tests_executed": False,
            "exit_code": None,
            "output": None,
            "reason": "The submitted code has not been executed by a trusted isolated runner."
        }
    }), 200

@app.post("/patch")
def propose_patch():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required."}), 400

    original = data.get("original_code")
    proposed = data.get("proposed_code")
    explanation = data.get("explanation")

    if not isinstance(original, str) or not original.strip():
        return jsonify({"error": "original_code is required."}), 400

    if not isinstance(proposed, str) or not proposed.strip():
        return jsonify({"error": "proposed_code is required."}), 400

    if not isinstance(explanation, str) or not explanation.strip():
        return jsonify({"error": "explanation is required."}), 400

    if len(original) > 50000 or len(proposed) > 50000:
        return jsonify({"error": "Code exceeds 50000 characters."}), 400

    if len(explanation) > 2000:
        return jsonify({"error": "Explanation exceeds 2000 characters."}), 400

    patch = create_patch(original, proposed, explanation)
    return jsonify({
        "project": "PATCHPROOF AI",
        "patch": patch,
        "verification": {
            "status": "UNVERIFIED",
            "tests_executed": False,
            "reason": "A proposed patch has not been tested."
        }
    }), 200



@app.post("/regression-tests")
def regression_tests():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required."}), 400

    bug = data.get("bug_description")
    original = data.get("original_code")
    proposed = data.get("proposed_code", "")

    if not isinstance(bug, str) or not bug.strip():
        return jsonify({"error": "bug_description is required."}), 400

    if not isinstance(original, str) or not original.strip():
        return jsonify({"error": "original_code is required."}), 400

    if not isinstance(proposed, str):
        return jsonify({"error": "proposed_code must be a string."}), 400

    if len(bug) > 2000:
        return jsonify({"error": "Bug description exceeds 2000 characters."}), 400

    if len(original) > 50000 or len(proposed) > 50000:
        return jsonify({"error": "Code exceeds 50000 characters."}), 400

    result = generate_regression_tests(bug, original, proposed)

    return jsonify({
        "project": "PATCHPROOF AI",
        "regression_tests": result
    }), 200



@app.post("/verify")
def verify():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required."}), 400

    original = data.get("original_code")
    test_suite = data.get("test_suite")
    evidence = data.get("evidence")

    if not isinstance(original, str) or not original.strip():
        return jsonify({"error": "original_code is required."}), 400

    if not isinstance(test_suite, str) or not test_suite.strip():
        return jsonify({"error": "test_suite is required."}), 400

    if len(original) > 50000 or len(test_suite) > 50000:
        return jsonify({"error": "Code or test suite exceeds 50000 characters."}), 400

    result = verify_execution_evidence(
        evidence,
        os.environ.get("PATCHPROOF_RUNNER_SECRET"),
        original,
        test_suite
    )

    return jsonify({
        "project": "PATCHPROOF AI",
        "verification": result
    }), 200



@app.post("/run-tests")
def run_tests():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required."}), 400

    original = data.get("original_code")
    test_suite = data.get("test_suite")

    if not isinstance(original, str) or not original.strip():
        return jsonify({"error": "original_code is required."}), 400

    if not isinstance(test_suite, str) or not test_suite.strip():
        return jsonify({"error": "test_suite is required."}), 400

    if len(original) > 50000 or len(test_suite) > 50000:
        return jsonify({"error": "Code or test suite exceeds 50000 characters."}), 400

    result = request_test_execution(original, test_suite)

    return jsonify({
        "project": "PATCHPROOF AI",
        "execution": result,
        "verification": {
            "status": "UNVERIFIED",
            "tests_executed": False
        }
    }), 200



@app.post("/issues")
def create_issue_api():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required."}), 400

    bug = data.get("bug_description")
    code = data.get("code")

    if not isinstance(bug, str):
        bug = ""

    if not isinstance(code, str) or not code.strip():
        return jsonify({"error": "code is required."}), 400

    bug = bug.strip() or "Code-only investigation (no bug description supplied)"
    code = code.strip()

    if len(bug) > 2000 or len(code) > 50000:
        return jsonify({"error": "Input exceeds the allowed size."}), 400

    analysis = analyze_code(bug, code)

    issue = create_issue(bug, code, analysis)

    return jsonify({
        "message": "Issue saved successfully.",
        "issue": issue
    }), 201


@app.get("/issues")
def get_issues_api():
    return jsonify({"issues": list_issues()}), 200


@app.get("/issues/<issue_id>")
def get_issue_api(issue_id):
    issue = get_issue(issue_id)

    if issue is None:
        return jsonify({"error": "Issue not found."}), 404

    return jsonify({"issue": issue}), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=False)

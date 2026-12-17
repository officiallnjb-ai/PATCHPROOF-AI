import ast


def generate_regression_tests(bug_description, original_code, proposed_code=""):
    bug = bug_description.lower()
    source = proposed_code.strip() or original_code

    cases = []

    def add_case(name, purpose, inputs, expected, test_code=None):
        cases.append({
            "name": name,
            "purpose": purpose,
            "inputs": inputs,
            "expected_behavior": expected,
            "test_code": test_code,
            "execution_status": "NOT_EXECUTED"
        })

    function_name = None
    syntax_valid = True

    try:
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                if node.name.lower() in ("add", "addition", "sum"):
                    positional = node.args.posonlyargs + node.args.args
                    if len(positional) >= 2:
                        function_name = node.name
                        break
    except SyntaxError:
        syntax_valid = False

    if function_name and any(
        word in bug for word in ("addition", "add", "sum")
    ):
        add_case(
            "reproduce_reported_bug",
            "Check that adding two positive numbers returns their sum.",
            {"a": 2, "b": 3},
            5,
            f"assert {function_name}(2, 3) == 5"
        )
        add_case(
            "handle_zero",
            "Check addition when one input is zero.",
            {"a": 0, "b": 5},
            5,
            f"assert {function_name}(0, 5) == 5"
        )
        add_case(
            "handle_negative_number",
            "Check addition with a negative input.",
            {"a": -2, "b": 3},
            1,
            f"assert {function_name}(-2, 3) == 1"
        )
    else:
        add_case(
            "reproduce_reported_bug",
            "Create an input that reliably triggers the reported bug.",
            None,
            "The observed incorrect behaviour must no longer occur."
        )
        add_case(
            "verify_expected_behavior",
            "Test the corrected behaviour using the expected result.",
            None,
            "The output must match the documented expected behaviour."
        )
        add_case(
            "check_boundary_conditions",
            "Test empty, minimum, maximum, or unusual valid inputs.",
            None,
            "Boundary inputs must be handled correctly."
        )

    return {
        "status": "GENERATED_SPECIFICATIONS",
        "analysis_type": "rule_based",
        "source_syntax_valid": syntax_valid,
        "test_count": len(cases),
        "tests": cases,
        "execution": {
            "executed": False,
            "result": "UNVERIFIED",
            "reason": "Test generation does not execute the submitted code."
        }
    }

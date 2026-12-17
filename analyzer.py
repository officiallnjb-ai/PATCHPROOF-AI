import ast
import re


def analyze_code(bug_description="", code=None):
    if code is None:
        code = bug_description
        bug_description = ""
    findings = []
    bug = bug_description.lower()

    def add_finding(rule, severity, message, line=None):
        findings.append({
            "rule": rule,
            "severity": severity,
            "message": message,
            "line": line
        })

    # Check Python syntax without executing submitted code.
    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        add_finding(
            "PYTHON_SYNTAX_ERROR",
            "high",
            f"Python syntax error: {error.msg}",
            error.lineno
        )
        return {
            "language": "python",
            "findings": findings,
            "syntax_valid": False,
            "analysis_type": "static_heuristic"
        }

    lines = code.splitlines()

    # Detect unfinished implementation markers.
    for number, line in enumerate(lines, start=1):
        if re.search(r"\bTODO\b|\bFIXME\b", line, re.I):
            add_finding(
                "UNFINISHED_CODE",
                "medium",
                "This line contains a TODO or FIXME marker.",
                number
            )

        if re.search(r"\beval\s*\(", line):
            add_finding(
                "DYNAMIC_EVALUATION",
                "high",
                "eval() dynamically evaluates input and requires careful security review.",
                number
            )

        if re.match(r"^\s*except\s*:", line):
            add_finding(
                "BARE_EXCEPTION",
                "medium",
                "Bare except catches almost every exception and may hide errors.",
                number
            )

        if re.match(r"^\s*pass\s*(#.*)?$", line):
            add_finding(
                "EMPTY_IMPLEMENTATION",
                "low",
                "This statement does nothing; check whether implementation is missing.",
                number
            )

    # Detect common mutable default arguments.
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defaults = node.args.defaults + [
                item for item in node.args.kw_defaults
                if item is not None
            ]

            for default in defaults:
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    add_finding(
                        "MUTABLE_DEFAULT_ARGUMENT",
                        "medium",
                        f"Function '{node.name}' uses a mutable default argument.",
                        default.lineno
                    )

    # A narrow, explainable check for an addition bug.
    if (
        any(word in bug for word in ("addition", "add", "sum"))
        or any(
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name.lower() in ("add", "addition", "sum")
            for node in ast.walk(tree)
        )
    ):
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                if node.name.lower() in ("add", "addition", "sum"):
                    for child in ast.walk(node):
                        if isinstance(child, ast.Return):
                            if isinstance(child.value, ast.BinOp):
                                if isinstance(child.value.op, ast.Sub):
                                    add_finding(
                                        "POSSIBLE_OPERATOR_MISMATCH",
                                        "high",
                                        "The reported issue concerns addition, but this function returns a subtraction expression.",
                                        child.lineno
                                    )

    if not findings:
        add_finding(
            "NO_KNOWN_PATTERN_FOUND",
            "info",
            "No known suspicious pattern was detected. This does not prove the code is correct."
        )

    return {
        "language": "python",
        "findings": findings,
        "syntax_valid": True,
        "analysis_type": "static_heuristic"
    }

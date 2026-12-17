import ast
import difflib
import re


def create_patch(original_code, proposed_code, explanation):
    if not all(isinstance(v, str) for v in
               (original_code, proposed_code, explanation)):
        raise ValueError("Patch inputs must be strings.")

    if not original_code.strip():
        raise ValueError("Original code cannot be empty.")

    if original_code == proposed_code:
        return {
            "status": "NO_CHANGES",
            "has_changes": False,
            "explanation": explanation,
            "original_code": original_code,
            "proposed_code": proposed_code,
            "diff": "",
            "verified": False,
            "tests_executed": False
        }

    diff = "".join(difflib.unified_diff(
        original_code.splitlines(keepends=True),
        proposed_code.splitlines(keepends=True),
        fromfile="original.py",
        tofile="proposed.py"
    ))

    return {
        "status": "PROPOSED",
        "has_changes": True,
        "explanation": explanation,
        "original_code": original_code,
        "proposed_code": proposed_code,
        "diff": diff,
        "verified": False,
        "tests_executed": False
    }


def propose_known_fix(original_code, findings):
    if not any(
        item.get("rule") == "POSSIBLE_OPERATOR_MISMATCH"
        for item in findings
    ):
        return None

    try:
        tree = ast.parse(original_code)
    except SyntaxError:
        return None

    target_line = None

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.name.lower() not in ("add", "addition", "sum"):
            continue

        for child in ast.walk(node):
            if not (
                isinstance(child, ast.Return)
                and isinstance(child.value, ast.BinOp)
                and isinstance(child.value.op, ast.Sub)
                and isinstance(child.value.left, ast.Name)
                and isinstance(child.value.right, ast.Name)
            ):
                continue
            target_line = child.lineno
            break

    if target_line is None:
        return None

    lines = original_code.splitlines(keepends=True)
    if not 1 <= target_line <= len(lines):
        return None

    pattern = (
        r"^(\s*return\s+)([A-Za-z_]\w*)(\s*)-(\s*)"
        r"([A-Za-z_]\w*)(\s*(?:#.*)?\n?)$"
    )
    match = re.match(pattern, lines[target_line - 1])

    if not match:
        return None

    parts = match.groups()
    lines[target_line - 1] = (
        parts[0] + parts[1] + parts[2] + "+"
        + parts[3] + parts[4] + parts[5]
    )

    return create_patch(
        original_code,
        "".join(lines),
        "The function name suggests addition, but its return expression subtracts. This proposed change replaces subtraction with addition. Review and test before using."
    )

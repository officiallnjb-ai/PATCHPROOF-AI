import difflib


def create_patch(original_code, proposed_code, explanation):
    if not isinstance(original_code, str) or not original_code.strip():
        raise ValueError("Original code is required.")

    if not isinstance(proposed_code, str) or not proposed_code.strip():
        raise ValueError("Proposed code is required.")

    if not isinstance(explanation, str) or not explanation.strip():
        raise ValueError("Patch explanation is required.")

    original_lines = original_code.splitlines(keepends=True)
    proposed_lines = proposed_code.splitlines(keepends=True)

    diff = "".join(difflib.unified_diff(
        original_lines,
        proposed_lines,
        fromfile="original",
        tofile="proposed",
        lineterm="\n"
    ))

    return {
        "status": "PROPOSED",
        "explanation": explanation.strip(),
        "original_code": original_code,
        "proposed_code": proposed_code,
        "diff": diff,
        "has_changes": original_code != proposed_code,
        "verified": False
    }

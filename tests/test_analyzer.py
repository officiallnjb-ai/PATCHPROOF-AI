from analyzer import analyze_code


def test_detects_operator_mismatch():
    result = analyze_code(
        "Addition gives the wrong result",
        "def add(a, b):\n    return a - b"
    )
    assert any(
        item["rule"] == "POSSIBLE_OPERATOR_MISMATCH"
        for item in result["findings"]
    )


def test_detects_syntax_error():
    result = analyze_code("Syntax problem", "def broken(:")
    assert result["syntax_valid"] is False


def test_detects_eval():
    result = analyze_code("Security problem", "result = eval(user_input)")
    assert any(
        item["rule"] == "DYNAMIC_EVALUATION"
        for item in result["findings"]
    )


def test_detects_mutable_default():
    result = analyze_code(
        "Unexpected shared data",
        "def collect(items=[]):\n    items.append(1)\n    return items"
    )
    assert any(
        item["rule"] == "MUTABLE_DEFAULT_ARGUMENT"
        for item in result["findings"]
    )


def test_no_false_claim_of_correctness():
    result = analyze_code("Unknown bug", "def hello(): return 'hello'")
    assert result["analysis_type"] == "static_heuristic"
    assert result["findings"]

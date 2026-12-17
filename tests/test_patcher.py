from patcher import create_patch
from app import app


def test_creates_patch_diff():
    result = create_patch(
        "def add(a, b):\n    return a - b\n",
        "def add(a, b):\n    return a + b\n",
        "Correct the arithmetic operator."
    )
    assert result["has_changes"] is True
    assert "-    return a - b" in result["diff"]
    assert "+    return a + b" in result["diff"]


def test_patch_is_never_marked_verified():
    result = create_patch(
        "x = 1",
        "x = 2",
        "Change the value."
    )
    assert result["status"] == "PROPOSED"
    assert result["verified"] is False


def test_identical_code_has_no_changes():
    result = create_patch("x = 1", "x = 1", "No changes.")
    assert result["has_changes"] is False
    assert result["diff"] == ""


def test_rejects_empty_original():
    try:
        create_patch("", "x = 2", "Change value.")
        assert False
    except ValueError:
        pass


def test_patch_api():
    client = app.test_client()
    response = client.post("/patch", json={
        "original_code": "def add(a,b): return a-b",
        "proposed_code": "def add(a,b): return a+b",
        "explanation": "Use addition instead of subtraction."
    })

    assert response.status_code == 200
    assert response.json["patch"]["status"] == "PROPOSED"
    assert response.json["verification"]["status"] == "UNVERIFIED"


def test_patch_api_rejects_missing_fields():
    client = app.test_client()
    response = client.post("/patch", json={
        "original_code": "x = 1"
    })
    assert response.status_code == 400

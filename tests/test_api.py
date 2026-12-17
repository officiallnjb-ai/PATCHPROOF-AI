import pytest
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    return app.test_client()


def test_home(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json["name"] == "PATCHPROOF AI"


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_analyze_valid_input(client):
    response = client.post("/analyze", json={
        "bug_description": "The function returns the wrong result.",
        "code": "def add(a, b): return a - b"
    })

    assert response.status_code == 200
    assert response.json["verification"]["status"] == "UNVERIFIED"
    assert response.json["verification"]["tests_executed"] is False
    assert response.json["patch"]["status"] == "NOT_GENERATED"


def test_missing_bug_description(client):
    response = client.post("/analyze", json={
        "code": "print('hello')"
    })
    assert response.status_code == 400


def test_missing_code(client):
    response = client.post("/analyze", json={
        "bug_description": "Something is broken."
    })
    assert response.status_code == 400


def test_empty_json(client):
    response = client.post("/analyze", json={})
    assert response.status_code == 400


def test_invalid_json(client):
    response = client.post(
        "/analyze",
        data="not json",
        content_type="application/json"
    )
    assert response.status_code == 400

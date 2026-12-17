import db
from app import app


def test_database_creates_and_retrieves_issue(tmp_path):
    database = tmp_path / "test.db"
    db.init_db(database)

    issue = db.create_issue(
        "Addition is broken.",
        "def add(a,b): return a-b",
        {"findings": []},
        database
    )

    saved = db.get_issue(issue["id"], database)

    assert saved["bug_description"] == "Addition is broken."
    assert saved["verification"]["status"] == "UNVERIFIED"


def test_database_records_audit_history(tmp_path):
    database = tmp_path / "audit.db"
    db.init_db(database)

    issue = db.create_issue(
        "Test bug",
        "x = 1",
        {},
        database
    )

    assert len(issue["audit_history"]) == 1
    assert issue["audit_history"][0]["event"] == "ISSUE_CREATED"


def test_database_updates_patch_and_records_event(tmp_path):
    database = tmp_path / "patch.db"
    db.init_db(database)

    issue = db.create_issue("Bug", "x=1", {}, database)

    updated = db.update_issue(
        issue["id"],
        "patch_json",
        {"status": "PROPOSED"},
        database
    )

    assert updated["patch"]["status"] == "PROPOSED"
    assert len(updated["audit_history"]) == 2


def test_database_rejects_unsupported_field(tmp_path):
    database = tmp_path / "invalid.db"
    db.init_db(database)

    try:
        db.update_issue("unknown", "original_code", "bad", database)
        assert False
    except ValueError:
        pass


def test_create_issue_api(monkeypatch, tmp_path):
    database = tmp_path / "api.db"
    monkeypatch.setattr(db, "DB_PATH", database)
    db.init_db()

    client = app.test_client()
    response = client.post("/issues", json={
        "bug_description": "Addition returns the wrong result.",
        "code": "def add(a,b): return a-b"
    })

    assert response.status_code == 201
    assert response.json["issue"]["verification"]["status"] == "UNVERIFIED"


def test_list_issues_api(monkeypatch, tmp_path):
    database = tmp_path / "list.db"
    monkeypatch.setattr(db, "DB_PATH", database)
    db.init_db()

    db.create_issue("A bug", "x=1", {})

    response = app.test_client().get("/issues")

    assert response.status_code == 200
    assert len(response.json["issues"]) == 1


def test_get_issue_api(monkeypatch, tmp_path):
    database = tmp_path / "get.db"
    monkeypatch.setattr(db, "DB_PATH", database)
    db.init_db()

    issue = db.create_issue("A bug", "x=1", {})

    response = app.test_client().get("/issues/" + issue["id"])

    assert response.status_code == 200
    assert response.json["issue"]["id"] == issue["id"]


def test_missing_issue_returns_404(monkeypatch, tmp_path):
    database = tmp_path / "missing.db"
    monkeypatch.setattr(db, "DB_PATH", database)
    db.init_db()

    response = app.test_client().get("/issues/not-a-real-id")

    assert response.status_code == 404

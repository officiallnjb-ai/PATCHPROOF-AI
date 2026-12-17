import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).with_name("patchproof.db")


def now():
    return datetime.now(timezone.utc).isoformat()


def connect(db_path=None):
    path = db_path or DB_PATH
    connection = sqlite3.connect(str(path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(db_path=None):
    with connect(db_path) as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS issues (
                id TEXT PRIMARY KEY,
                bug_description TEXT NOT NULL,
                original_code TEXT NOT NULL,
                analysis_json TEXT NOT NULL,
                patch_json TEXT,
                regression_json TEXT,
                verification_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                issue_id TEXT NOT NULL,
                event TEXT NOT NULL,
                details_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(issue_id) REFERENCES issues(id)
            );
        """)


def create_issue(bug_description, original_code, analysis, db_path=None):
    issue_id = str(uuid.uuid4())
    timestamp = now()

    verification = {
        "status": "UNVERIFIED",
        "tests_executed": False
    }

    with connect(db_path) as conn:
        conn.execute("""
            INSERT INTO issues (
                id, bug_description, original_code,
                analysis_json, verification_json,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            issue_id,
            bug_description,
            original_code,
            json.dumps(analysis),
            json.dumps(verification),
            timestamp,
            timestamp
        ))

        conn.execute("""
            INSERT INTO audit_events (
                issue_id, event, details_json, created_at
            ) VALUES (?, ?, ?, ?)
        """, (
            issue_id,
            "ISSUE_CREATED",
            json.dumps({"verification": "UNVERIFIED"}),
            timestamp
        ))

    return get_issue(issue_id, db_path)


def update_issue(issue_id, field, value, db_path=None):
    allowed = {
        "patch_json",
        "regression_json",
        "verification_json"
    }

    if field not in allowed:
        raise ValueError("Unsupported issue field.")

    timestamp = now()

    with connect(db_path) as conn:
        cursor = conn.execute(
            f"UPDATE issues SET {field} = ?, updated_at = ? WHERE id = ?",
            (json.dumps(value), timestamp, issue_id)
        )

        if cursor.rowcount == 0:
            return None

        conn.execute("""
            INSERT INTO audit_events (
                issue_id, event, details_json, created_at
            ) VALUES (?, ?, ?, ?)
        """, (
            issue_id,
            field.replace("_json", "").upper() + "_UPDATED",
            json.dumps(value),
            timestamp
        ))

    return get_issue(issue_id, db_path)


def get_issue(issue_id, db_path=None):
    with connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM issues WHERE id = ?", (issue_id,)
        ).fetchone()

        if row is None:
            return None

        issue = dict(row)

        for field in (
            "analysis_json",
            "patch_json",
            "regression_json",
            "verification_json"
        ):
            raw = issue.pop(field)
            issue[field.replace("_json", "")] = (
                json.loads(raw) if raw else None
            )

        events = conn.execute("""
            SELECT event, details_json, created_at
            FROM audit_events
            WHERE issue_id = ?
            ORDER BY id ASC
        """, (issue_id,)).fetchall()

        issue["audit_history"] = [
            {
                "event": event["event"],
                "details": json.loads(event["details_json"]),
                "created_at": event["created_at"]
            }
            for event in events
        ]

        return issue


def list_issues(db_path=None):
    with connect(db_path) as conn:
        rows = conn.execute("""
            SELECT id, bug_description, verification_json,
                   created_at, updated_at
            FROM issues
            ORDER BY created_at DESC
        """).fetchall()

    return [
        {
            "id": row["id"],
            "bug_description": row["bug_description"],
            "verification": json.loads(row["verification_json"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"]
        }
        for row in rows
    ]

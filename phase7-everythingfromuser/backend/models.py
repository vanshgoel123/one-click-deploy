from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().parent.parent / "database" / "db.sqlite3"


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS apps(
                id TEXT PRIMARY KEY,
                repo TEXT NOT NULL,
                url TEXT NOT NULL,
                status TEXT NOT NULL,
                instance_id TEXT UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Lightweight migration for older DB files.
        cur.execute("PRAGMA table_info(apps)")
        columns = {row[1] for row in cur.fetchall()}
        if "created_at" not in columns:
            cur.execute(
                "ALTER TABLE apps ADD COLUMN created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"
            )
        if "updated_at" not in columns:
            cur.execute(
                "ALTER TABLE apps ADD COLUMN updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"
            )

        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_apps_status_updated ON apps(status, updated_at DESC)"
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_apps_instance_id ON apps(instance_id)"
        )

def save_app(app_id, repo, url, instance_id):
    with _conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO apps (id, repo, url, status, instance_id)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                repo=excluded.repo,
                url=excluded.url,
                status=excluded.status,
                instance_id=excluded.instance_id,
                updated_at=CURRENT_TIMESTAMP
            """,
            (app_id, repo, url, "RUNNING", instance_id),
        )

def get_apps():
    with _conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, repo, url, status, instance_id, created_at, updated_at
            FROM apps
            ORDER BY updated_at DESC
            """
        )
        rows = cur.fetchall()
    return [dict(row) for row in rows]

def update_status(instance_id, status):
    with _conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "UPDATE apps SET status=?, updated_at=CURRENT_TIMESTAMP WHERE instance_id=?",
            (status, instance_id),
        )
"""
Lightweight SQLite persistence for FloodSentinel alert dispatch states.
"""

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Dict, Optional

from api.config import settings


def _ensure_db_dir(db_path: str) -> None:
    parent = os.path.dirname(os.path.abspath(db_path))
    if parent:
        os.makedirs(parent, exist_ok=True)


@contextmanager
def get_connection(db_path: Optional[str] = None):
    target_path = db_path or settings.db_path
    _ensure_db_dir(target_path)
    conn = sqlite3.connect(target_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS alert_dispatches (
                site_id TEXT PRIMARY KEY,
                dispatched INTEGER NOT NULL DEFAULT 1,
                operator TEXT,
                notes TEXT,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
        yield conn
    finally:
        conn.close()


def list_dispatches(db_path: Optional[str] = None) -> Dict[str, dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT site_id, dispatched, operator, notes, updated_at FROM alert_dispatches WHERE dispatched = 1"
        ).fetchall()
        return {
            row["site_id"]: {
                "site_id": row["site_id"],
                "dispatched": bool(row["dispatched"]),
                "operator": row["operator"],
                "notes": row["notes"],
                "updated_at": row["updated_at"],
            }
            for row in rows
        }


def upsert_dispatch(
    site_id: str,
    dispatched: bool = True,
    operator: Optional[str] = None,
    notes: Optional[str] = None,
    db_path: Optional[str] = None,
) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO alert_dispatches (site_id, dispatched, operator, notes, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(site_id) DO UPDATE SET
                dispatched = excluded.dispatched,
                operator = excluded.operator,
                notes = excluded.notes,
                updated_at = excluded.updated_at
            """,
            (site_id, int(dispatched), operator, notes, now),
        )
        conn.commit()
    return {
        "site_id": site_id,
        "dispatched": bool(dispatched),
        "operator": operator,
        "notes": notes,
        "updated_at": now,
    }


def delete_dispatch(site_id: str, db_path: Optional[str] = None) -> bool:
    with get_connection(db_path) as conn:
        cur = conn.execute("DELETE FROM alert_dispatches WHERE site_id = ?", (site_id,))
        conn.commit()
        return cur.rowcount > 0


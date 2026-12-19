"""SQLite access layer — stdlib sqlite3, parameterized queries only.

Security: every statement uses `?` placeholders; user data is never
interpolated into SQL strings (see SECURITY.md).
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from typing import Any

from flask import current_app, has_app_context

from .config import Config

SCHEMA = """
CREATE TABLE IF NOT EXISTS predictions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at      TEXT    NOT NULL,
    input_json      TEXT    NOT NULL,
    predicted_class TEXT    NOT NULL,
    probability     REAL    NOT NULL,
    model_version   TEXT    NOT NULL
);
"""


def _resolve_path(db_path: str | None) -> str:
    """Explicit path > current app's config > module default."""
    if db_path is not None:
        return db_path
    if has_app_context():
        return current_app.config["DATABASE_PATH"]
    return Config.DATABASE_PATH


def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Open a connection with dict-like row access."""
    conn = sqlite3.connect(_resolve_path(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str | None = None) -> None:
    """Create the schema if absent (idempotent; safe at startup)."""
    with closing(get_connection(db_path)) as conn, conn:
        conn.executescript(SCHEMA)


def insert_prediction(
    input_features: dict[str, Any],
    predicted_class: str,
    probability: float,
    model_version: str,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Persist one prediction and return the created row as a dict."""
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with closing(get_connection(db_path)) as conn, conn:
        cursor = conn.execute(
            "INSERT INTO predictions (created_at, input_json, predicted_class,"
            " probability, model_version) VALUES (?, ?, ?, ?, ?)",
            (
                created_at,
                json.dumps(input_features),
                predicted_class,
                probability,
                model_version,
            ),
        )
        row = conn.execute(
            "SELECT * FROM predictions WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return dict(row)


def list_predictions(db_path: str | None = None) -> list[dict[str, Any]]:
    """Return all predictions, newest first."""
    with closing(get_connection(db_path)) as conn:
        rows = conn.execute(
            "SELECT * FROM predictions ORDER BY id DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def get_prediction(
    prediction_id: int, db_path: str | None = None
) -> dict[str, Any] | None:
    """Return one prediction by id, or None when absent."""
    with closing(get_connection(db_path)) as conn:
        row = conn.execute(
            "SELECT * FROM predictions WHERE id = ?", (prediction_id,)
        ).fetchone()
    return dict(row) if row is not None else None


def delete_prediction(prediction_id: int, db_path: str | None = None) -> bool:
    """Delete one prediction by id; True when a row was removed."""
    with closing(get_connection(db_path)) as conn, conn:
        cursor = conn.execute(
            "DELETE FROM predictions WHERE id = ?", (prediction_id,)
        )
    return cursor.rowcount > 0
"""SQLite persistence for detection history."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from app.config import app_data_dir, resource_path


class DatabaseManager:
    """Creates and writes the application's local SQLite database."""

    def __init__(self, database_path: str | Path | None = None) -> None:
        self.database_path = Path(database_path) if database_path else app_data_dir() / "detections.db"
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        schema_path = resource_path("database/schema.sql")
        if schema_path.exists():
            schema = schema_path.read_text(encoding="utf-8")
        else:
            schema = """
            CREATE TABLE IF NOT EXISTS detection_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_name TEXT NOT NULL,
                media_type TEXT NOT NULL,
                detected_at TEXT NOT NULL,
                object_counts_json TEXT NOT NULL,
                total_objects INTEGER NOT NULL,
                unknown_objects INTEGER NOT NULL,
                output_path TEXT,
                model_name TEXT,
                average_confidence REAL
            );
            CREATE TABLE IF NOT EXISTS detection_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                record_id INTEGER NOT NULL REFERENCES detection_records(id) ON DELETE CASCADE,
                object_name TEXT NOT NULL,
                object_count INTEGER NOT NULL,
                is_unknown INTEGER NOT NULL DEFAULT 0
            );
            """
        with self._connect() as conn:
            conn.executescript(schema)

    def save_detection(self, *, file_name: str, media_type: str,
                       object_counts: dict[str, int], total_objects: int,
                       unknown_objects: int, output_path: str | None,
                       model_name: str, average_confidence: float | None,
                       detected_at: str | None = None) -> int:
        """Persist a detection summary and its per-class counts; return its ID."""
        timestamp = detected_at or datetime.now().astimezone().isoformat(timespec="seconds")
        payload = json.dumps(object_counts, ensure_ascii=False, sort_keys=True)
        with self._connect() as conn:
            cursor = conn.execute(
                """INSERT INTO detection_records
                   (file_name, media_type, detected_at, object_counts_json,
                    total_objects, unknown_objects, output_path, model_name,
                    average_confidence)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (file_name, media_type, timestamp, payload, int(total_objects),
                 int(unknown_objects), output_path, model_name, average_confidence),
            )
            record_id = int(cursor.lastrowid)
            for object_name, count in object_counts.items():
                if int(count) > 0:
                    conn.execute(
                        """INSERT INTO detection_items
                           (record_id, object_name, object_count, is_unknown)
                           VALUES (?, ?, ?, 0)""",
                        (record_id, str(object_name), int(count)),
                    )
            if unknown_objects > 0:
                conn.execute(
                    """INSERT INTO detection_items
                       (record_id, object_name, object_count, is_unknown)
                       VALUES (?, 'Unknown', ?, 1)""",
                    (record_id, int(unknown_objects)),
                )
            return record_id

    def list_recent(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM detection_records ORDER BY id DESC LIMIT ?", (int(limit),)
            ).fetchall()
            return [dict(row) for row in rows]

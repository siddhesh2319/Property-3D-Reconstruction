-- SQLite schema for Micro Integrated Object Detection Desktop Application.
-- The application creates this database automatically in the user's app-data folder.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS detection_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name TEXT NOT NULL,
    media_type TEXT NOT NULL CHECK (media_type IN ('image', 'video')),
    detected_at TEXT NOT NULL,
    object_counts_json TEXT NOT NULL DEFAULT '{}',
    total_objects INTEGER NOT NULL DEFAULT 0 CHECK (total_objects >= 0),
    unknown_objects INTEGER NOT NULL DEFAULT 0 CHECK (unknown_objects >= 0),
    output_path TEXT,
    model_name TEXT,
    average_confidence REAL
);

CREATE TABLE IF NOT EXISTS detection_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    record_id INTEGER NOT NULL,
    object_name TEXT NOT NULL,
    object_count INTEGER NOT NULL CHECK (object_count >= 0),
    is_unknown INTEGER NOT NULL DEFAULT 0 CHECK (is_unknown IN (0, 1)),
    FOREIGN KEY (record_id) REFERENCES detection_records(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_detection_records_detected_at
    ON detection_records(detected_at);
CREATE INDEX IF NOT EXISTS idx_detection_items_record_id
    ON detection_items(record_id);

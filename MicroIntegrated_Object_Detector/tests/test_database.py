from pathlib import Path

from app.services.database import DatabaseManager


def test_save_detection_creates_record_and_items(tmp_path: Path):
    database = DatabaseManager(tmp_path / "test.db")
    record_id = database.save_detection(
        file_name="sample.jpg",
        media_type="image",
        object_counts={"person": 2, "car": 1},
        total_objects=4,
        unknown_objects=1,
        output_path="outputs/sample_detected.jpg",
        model_name="best.pt",
        average_confidence=0.84,
    )
    assert record_id == 1
    recent = database.list_recent()
    assert len(recent) == 1
    assert recent[0]["file_name"] == "sample.jpg"
    assert recent[0]["total_objects"] == 4
    assert recent[0]["unknown_objects"] == 1
    assert '"person": 2' in recent[0]["object_counts_json"]

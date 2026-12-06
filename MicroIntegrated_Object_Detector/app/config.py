"""Configuration and application paths.

The writable database, logs, outputs and user configuration live under the
current user's application-data directory. This also works for a PyInstaller
build where the installation directory may be read-only.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

APP_NAME = "MicroIntegratedObjectDetector"
DEFAULT_CONFIG: dict[str, Any] = {
    "model_path": "yolov8n.pt",
    "confidence": 0.25,
    "image_size": 640,
    "known_classes": [],
    "output_directory": "outputs",
    "video_preview_interval": 12,
}


def resource_path(relative_path: str) -> Path:
    """Return a path to a bundled read-only resource."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return base / relative_path


def project_root() -> Path:
    """Return the source root (or PyInstaller extraction root)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def app_data_dir() -> Path:
    """Return a stable per-user writable directory."""
    override = os.environ.get("MICRO_INTEGRATED_DATA_DIR")
    if override:
        path = Path(override).expanduser()
        path.mkdir(parents=True, exist_ok=True)
        return path
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    path = base / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_output_dir(config: dict[str, Any]) -> Path:
    value = str(config.get("output_directory", "outputs"))
    candidate = Path(value)
    if candidate.is_absolute():
        path = candidate
    else:
        path = app_data_dir() / candidate
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_config() -> dict[str, Any]:
    """Load the user's config, creating it from the bundled defaults once."""
    user_config = app_data_dir() / "config.json"
    if not user_config.exists():
        bundled = resource_path("config.json")
        if bundled.exists():
            shutil.copy2(bundled, user_config)
        else:
            user_config.write_text(json.dumps(DEFAULT_CONFIG, indent=2), encoding="utf-8")

    try:
        loaded = json.loads(user_config.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            raise ValueError("Configuration root must be a JSON object.")
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        raise RuntimeError(f"Unable to read configuration file {user_config}: {exc}") from exc

    merged = DEFAULT_CONFIG | loaded
    merged["known_classes"] = [str(x).strip() for x in merged.get("known_classes", []) if str(x).strip()]
    merged["confidence"] = max(0.01, min(float(merged["confidence"]), 0.99))
    merged["image_size"] = max(160, int(merged["image_size"]))
    return merged


def resolve_model_path(configured_path: str) -> str:
    """Resolve a configured model path while allowing Ultralytics model aliases.

    A bare value such as ``yolov8n.pt`` is intentionally returned unchanged;
    Ultralytics can fetch that official starter checkpoint on first run. For
    fully offline operation, place the trained checkpoint in ``weights/`` and
    set its relative path in the user config.
    """
    path = Path(configured_path).expanduser()
    if path.is_absolute():
        return str(path)
    if path.parent == Path(".") and path.suffix.lower() == ".pt":
        # A bare model filename may be a built-in Ultralytics checkpoint alias.
        local_candidate = app_data_dir() / path.name
        if local_candidate.exists():
            return str(local_candidate)
        return configured_path
    # In PyInstaller onedir builds, bundled data is extracted under _MEIPASS
    # (often the _internal directory), not necessarily beside the EXE.
    bundled_candidate = resource_path(configured_path)
    if bundled_candidate.exists():
        return str(bundled_candidate)
    candidate = project_root() / path
    if candidate.exists():
        return str(candidate)
    user_candidate = app_data_dir() / path
    if user_candidate.exists():
        return str(user_candidate)
    return str(candidate)

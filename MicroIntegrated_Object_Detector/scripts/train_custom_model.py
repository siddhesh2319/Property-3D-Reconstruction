"""Fine-tune a YOLO detector on the company's labelled dataset.

Example:
    python scripts/train_custom_model.py --data dataset.yaml --epochs 100 --imgsz 640

Dataset images and labels are not included; the company must provide them.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fine-tune a local YOLO object detector")
    parser.add_argument("--data", required=True, help="Path to the dataset YAML file")
    parser.add_argument("--model", default="yolov8n.pt", help="Pretrained .pt checkpoint or model alias")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--device", default=None, help="Examples: 0 for first GPU, cpu")
    parser.add_argument("--project", default="runs/company_training")
    parser.add_argument("--name", default="object_detector")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    data_path = Path(args.data).expanduser().resolve()
    if not data_path.exists():
        raise FileNotFoundError(f"Dataset YAML not found: {data_path}")
    if args.epochs <= 0 or args.imgsz <= 0 or args.batch <= 0:
        raise ValueError("epochs, imgsz and batch must be positive integers")

    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise RuntimeError("Install dependencies with: pip install -r requirements.txt") from exc

    model = YOLO(args.model)
    train_kwargs = {
        "data": str(data_path),
        "epochs": args.epochs,
        "imgsz": args.imgsz,
        "batch": args.batch,
        "project": args.project,
        "name": args.name,
        "exist_ok": True,
    }
    if args.device:
        train_kwargs["device"] = args.device

    results = model.train(**train_kwargs)
    save_dir = Path(getattr(results, "save_dir", Path(args.project) / args.name))
    best_candidate = save_dir / "weights" / "best.pt"
    if not best_candidate.exists():
        # Ultralytics may expose the resolved run directory through the trainer.
        trainer = getattr(model, "trainer", None)
        trainer_save_dir = Path(getattr(trainer, "save_dir", save_dir))
        best_candidate = trainer_save_dir / "weights" / "best.pt"
    if not best_candidate.exists():
        raise FileNotFoundError(f"Training completed, but best.pt was not found under {save_dir}")

    project_root = Path(__file__).resolve().parents[1]
    destination = project_root / "weights" / "best.pt"
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(best_candidate, destination)

    config_path = project_root / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
    config["model_path"] = "weights/best.pt"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    print(f"Training checkpoint copied to: {destination}")
    print("Project config.json now points to weights/best.pt.")
    print("For an already-installed app, update its user config under %LOCALAPPDATA%\\MicroIntegratedObjectDetector\\config.json too.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

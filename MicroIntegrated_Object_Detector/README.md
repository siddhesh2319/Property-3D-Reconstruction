# Micro Integrated — AI Object Detection Desktop Application

A Windows-oriented Python desktop application for local object detection in images and videos. It was scaffolded against the task brief supplied for **Micro Integrated Semiconductor Systems Pvt. Ltd.**

## What is included

- PySide6 desktop UI with company logo, Upload Image, Upload Video, Detect, Output and Send to Server buttons.
- Local Ultralytics YOLO inference; no cloud inference API is called.
- OpenCV image and frame-by-frame video processing with bounding boxes and labels.
- Object-wise totals, total detections, unknown count, average confidence and annotated output files.
- SQLite detection-history database and `database/schema.sql`.
- Custom dataset training script, Windows setup/launch/build scripts, and Inno Setup installer definition.
- Detailed implementation and handover notes in `docs/PROJECT_DOCUMENTATION.md`.

## Quick start (Windows 10/11)

1. Install 64-bit Python 3.10 or 3.11.
2. Extract this project folder.
3. Double-click `setup_windows.bat`.
4. Double-click `run_windows.bat`.
5. On first launch, the default `yolov8n.pt` checkpoint may be downloaded by Ultralytics. Subsequent inference is local. For offline use, place the approved `.pt` model in `weights/` and configure its path.

Manual setup:

```powershell
py -3.10 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## Configure a custom model

Edit `%LOCALAPPDATA%\MicroIntegratedObjectDetector\config.json` after first launch. Example:

```json
{
  "model_path": "weights/best.pt",
  "confidence": 0.25,
  "image_size": 640,
  "known_classes": ["component_a", "component_b", "component_c"],
  "output_directory": "outputs",
  "video_preview_interval": 12
}
```

`known_classes` controls which predicted class names are considered known. Predictions outside this list are drawn and counted as `Unknown`. If the list is empty, all model classes are treated as known except for a model class literally named `unknown` or `unidentified`.

## Train using company data

See `docs/PROJECT_DOCUMENTATION.md` for data preparation and training. A dataset YAML example is supplied as `dataset.yaml.example`; replace the paths and class names with the actual company dataset values. Then run:

```powershell
python scripts/train_custom_model.py --data dataset.yaml --epochs 100 --imgsz 640 --batch 16
```

The script copies the best checkpoint to `weights/best.pt` and updates the project-level `config.json`. If the desktop app has already been launched, also update the user config under `%LOCALAPPDATA%`.

## Build a Windows EXE and installer

```powershell
build_windows.bat
```

The PyInstaller build is created under `dist\MicroIntegratedObjectDetector\`. Install Inno Setup on Windows and compile `setup.iss` to create the installer in `installer_output\`.

The generated EXE and installer are **not included** in this source archive. They must be built on a Windows machine with the final model weights and tested on the target Windows version.

## License review before company deployment

Ultralytics states that private/internal business applications, proprietary deployments and commercial use may require its Enterprise license unless the application is released under AGPL-3.0 in compliance with its terms. Confirm this with the company before distributing or deploying the application. See `THIRD_PARTY_NOTICES.md` and the [official Ultralytics licensing page](https://www.ultralytics.com/license).

## Important implementation notes

- `Send to Server` stores the record in the local SQLite database. The task brief asks for local database persistence but does not provide a server URL, protocol, authentication or API contract. No remote upload is fabricated.
- Video counts are detection instances summed across frames, not unique tracked physical objects. Object tracking/unique-ID counts would require a tracking requirement and an ID-aware pipeline.
- “Unknown” is not true open-world recognition. A standard YOLO model only predicts classes it was trained/configured to recognize. The implementation marks predictions outside the configured allow-list as unknown. A genuine unknown-object detector needs a separate open-set/OOD method and validation data.
- The company dataset and trained company-specific weights were not part of the supplied brief. The included default model is for a starter demonstration; it must be evaluated and fine-tuned on the company's data before being treated as the production model.

## Project map

```text
MicroIntegrated_Object_Detector/
├── app/
│   ├── config.py
│   ├── main.py
│   ├── gui/main_window.py
│   ├── services/detector.py
│   ├── services/database.py
│   └── workers/detection_worker.py
├── assets/company_logo.png
├── database/schema.sql
├── docs/PROJECT_DOCUMENTATION.md
├── scripts/train_custom_model.py
├── tests/test_database.py
├── weights/README.md
├── config.json
├── dataset.yaml.example
├── requirements.txt
├── setup_windows.bat
├── run_windows.bat
├── build_windows.bat
├── setup.iss
└── main.py
```

## Verification

From the project root:

```powershell
python -m compileall app scripts main.py
python -m pytest -q
```

The tests cover database persistence. A full end-to-end acceptance test requires the target Windows environment, required dependencies, representative image/video files, and the actual company model/data.

# Project Documentation
## AI Object Detection Desktop Application

**Prepared for:** Micro Integrated Semiconductor Systems Pvt. Ltd.  
**Application type:** Windows desktop application  
**Language:** Python  
**Primary model framework:** Ultralytics YOLO  
**Image/video processing:** OpenCV  
**Desktop UI:** PySide6  
**Local persistence:** SQLite

---

## 1. Project objective

The application accepts an image or video from the user, runs an object detector locally, overlays bounding boxes and object labels, presents an object-count summary, and stores the resulting summary in a local database.

The implementation follows the requirements in the supplied Python Developer Task PDF:

| Brief requirement | Implementation |
|---|---|
| Company logo | `assets/company_logo.png`, shown in the desktop header |
| Upload Image | File picker for PNG, JPG, JPEG, BMP and WEBP |
| Upload Video | File picker for MP4, AVI, MOV, MKV and WMV |
| Detect | Runs the configured local YOLO model in a worker thread |
| Bounding boxes and names | OpenCV overlays class labels and confidence on detected regions |
| Video frame detection | Reads and processes video frame by frame |
| Output summary | Total detections, class-wise counts, unknown count and annotated output path |
| Send to Server | Saves the detection record to local SQLite, as specified by the database section of the brief |
| Local database | `database/schema.sql`, created automatically at first launch |
| Submission assets | Source, SQL schema, requirements, training script, packaging scripts and documentation |

The brief also asks for a Windows EXE and an installer. This source project includes build instructions and an Inno Setup definition; the actual Windows binaries need to be generated and tested on Windows with the final approved model weights.

## 2. High-level architecture

```text
                 ┌───────────────────────────────┐
                 │          Desktop UI           │
                 │            PySide6            │
                 └───────────────┬───────────────┘
                                 │ file + Detect action
                                 ▼
                 ┌───────────────────────────────┐
                 │       Detection Worker        │
                 │          QThread              │
                 └───────────────┬───────────────┘
                                 │
                 ┌───────────────▼───────────────┐
                 │       ObjectDetector          │
                 │        Ultralytics YOLO       │
                 └───────────────┬───────────────┘
                                 │ local model predictions
                                 ▼
                 ┌───────────────────────────────┐
                 │         OpenCV                │
                 │ boxes, labels, annotated file │
                 └───────────────┬───────────────┘
                                 │
                 ┌───────────────▼───────────────┐
                 │       Result Summary          │
                 │ counts + total + unknown      │
                 └───────────────┬───────────────┘
                                 │ Send to Server button
                                 ▼
                 ┌───────────────────────────────┐
                 │       SQLite Database         │
                 │ detections.db                 │
                 └───────────────────────────────┘
```

### 2.1 UI layer

`app/gui/main_window.py` builds the desktop screen. It owns file selection, preview rendering, button state, progress display, result presentation and database-save interaction. It does not run model inference in the UI thread.

### 2.2 Worker layer

`app/workers/detection_worker.py` executes the detection task in a `QThread`. This keeps a long video from freezing the window. The worker emits progress updates, preview frames, completion data or an error message.

### 2.3 Detection layer

`app/services/detector.py` loads the configured YOLO checkpoint and exposes separate image and video methods. It extracts class IDs, confidence scores and bounding-box coordinates from the model output. OpenCV draws the result and writes the annotated image/video to disk.

### 2.4 Persistence layer

`app/services/database.py` uses Python's built-in `sqlite3` module. It initializes the schema and saves one detection record plus class-level detail rows. The database is stored under the current user's local application-data folder rather than inside the installation directory.

## 3. Technology choices

### Python

Python is used for the application logic, model integration, data processing and packaging workflow.

### PySide6

PySide6 provides a native desktop GUI built with Qt. The interface includes the controls required by the task brief and remains responsive while inference runs in a background thread.

### Ultralytics YOLO

YOLO is a single-stage object detection family that predicts object classes and bounding boxes in one model pass. It is suitable for image and frame-level video inference. The implementation uses the Python package locally; it does not send input media to a cloud detection service.

The starter configuration uses `yolov8n.pt` as an example checkpoint. The company should supply its labelled data so the team can compare an appropriate model size, train/fine-tune, and validate the checkpoint. The final production checkpoint should be placed at `weights/best.pt` and referenced by config.

### OpenCV

OpenCV reads still images and video frames, draws bounding boxes and labels, converts frames to a format suitable for the UI, and writes annotated media files.

### SQLite

SQLite is a self-contained relational database available through Python's standard library. It avoids the need to configure a separate database server for this task's local-storage requirement.

## 4. Application workflow

### Image workflow

1. User clicks **Upload Image**.
2. The file picker accepts a supported image format.
3. The application previews the selected image.
4. User clicks **Detect**.
5. The worker loads the configured local model and runs inference.
6. The detector extracts detections and draws boxes, labels and confidence scores.
7. The annotated image is saved in the configured output folder.
8. User clicks **Output** to view total, class-wise and unknown counts.
9. User clicks **Send to Server** to save the summary in SQLite.

### Video workflow

1. User clicks **Upload Video** and selects a supported video.
2. The first frame is shown as a preview.
3. User clicks **Detect**.
4. OpenCV reads each frame and the local YOLO model processes it.
5. The annotated frame is written to the output MP4; a preview frame is periodically sent to the UI.
6. Object counts are accumulated over all processed frames.
7. User clicks **Output** and may then save the summary to the local database.

**Counting definition:** video totals represent detection instances across frames. For example, a car visible in 100 frames can contribute 100 detections. This is not a unique-object count. Use an object tracker with stable track IDs if the business requirement is to count unique physical objects crossing a camera view.

## 5. Unknown-object handling — important limitation

Most standard YOLO object detectors are closed-set classifiers: they choose among the class labels represented by the trained model. They do not automatically know that an unfamiliar object is “unknown.”

To make the brief's unknown count operational, the application supports a class allow-list:

- When `known_classes` contains values, a prediction whose class name is not in that list is labelled and counted as `Unknown`.
- If `known_classes` is empty, all model classes are considered known except a class literally named `unknown` or `unidentified`.
- The unknown count is included in the total detections, while known classes are listed individually.

Example configuration:

```json
"known_classes": ["person", "car", "bottle"]
```

This only classifies out-of-allow-list predictions as unknown. It does not detect arbitrary unseen objects. A true unknown-object solution would need an additional out-of-distribution/open-set method, a clearly defined confidence policy, representative unknown validation data and an agreed acceptance metric. Do not present the current allow-list implementation as a validated open-world recognition model.

## 6. Model and company data preparation

The supplied task brief says the company will provide the data. That dataset was not present in the uploaded task PDF, so model selection and fine-tuning cannot be completed from the brief alone.

Before training, confirm:

- Which object classes the application must detect.
- Whether images, videos, or both are available for training and validation.
- Whether labels use YOLO bounding-box format.
- Whether classes are mutually exclusive and how partially visible/overlapping objects should be labelled.
- Whether train/validation/test splits are separated by capture session or source video to reduce leakage.
- What accuracy, recall, false-positive rate, inference speed and hardware requirements the company expects.

### Expected YOLO dataset layout

```text
company_dataset/
├── images/
│   ├── train/
│   ├── val/
│   └── test/          # optional, held back for final evaluation
└── labels/
    ├── train/
    ├── val/
    └── test/          # optional
```

Each image has a corresponding `.txt` label file. Each YOLO detection row is:

```text
<class_id> <x_center> <y_center> <width> <height>
```

Coordinates are normalized to the image width and height (range 0 to 1). Class IDs must match the order in the dataset YAML `names` section.

Copy `dataset.yaml.example` to `dataset.yaml`, update `path`, train/validation directories and class names, then run:

```powershell
python scripts/train_custom_model.py --data dataset.yaml --model yolov8n.pt --epochs 100 --imgsz 640 --batch 16
```

Use a GPU when available. The appropriate model size and hyperparameters must be determined by validation on the company's data; 100 epochs and 640 image size are starter values, not a guaranteed optimum.

After training, the script copies `best.pt` into `weights/best.pt`. Update the config under `%LOCALAPPDATA%\MicroIntegratedObjectDetector\config.json` if the app was already run once:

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

The confidence threshold and class allow-list should be set using validation data. Do not choose them merely because a demo image looks good.

## 7. Output definitions

- **Object-wise count:** number of detections per known class.
- **Unknown count:** number of detections classified as unknown by the allow-list/explicit unknown-class rule.
- **Total detected objects:** known detections plus unknown detections.
- **Average confidence:** arithmetic mean of confidence scores for all detections in this image/video. For videos, this is the mean across frame-level detection instances.
- **Annotated result:** the output media path containing bounding boxes and labels.

Default output filenames:

- Image: `<original_file_stem>_detected.jpg`
- Video: `<original_file_stem>_detected.mp4`

The result files and database are written under the app's local data directory by default:

`%LOCALAPPDATA%\MicroIntegratedObjectDetector\`

The database filename is `detections.db`.

## 8. Database design

The SQL definition is in `database/schema.sql`.

### detection_records

| Column | Description |
|---|---|
| `id` | Primary key |
| `file_name` | Original file name |
| `media_type` | `image` or `video` |
| `detected_at` | Local timezone timestamp in ISO format |
| `object_counts_json` | JSON-encoded known class count dictionary |
| `total_objects` | Total frame-level detection instances |
| `unknown_objects` | Unknown detections |
| `output_path` | Annotated image/video path |
| `model_name` | Model checkpoint filename |
| `average_confidence` | Average prediction confidence, if any detections exist |

### detection_items

Stores each class count as a separate relational row linked to `detection_records.id`. Unknown detections are stored as an item with `object_name = 'Unknown'` and `is_unknown = 1`.

### Example SQL query

```sql
-- Latest 20 detection runs
SELECT id, file_name, media_type, detected_at,
       total_objects, unknown_objects, model_name
FROM detection_records
ORDER BY id DESC
LIMIT 20;

-- Per-class count for a specific run
SELECT object_name, object_count, is_unknown
FROM detection_items
WHERE record_id = 1
ORDER BY is_unknown, object_name;
```

## 9. Configuration and local files

The application copies the default project `config.json` into the user-data directory on first launch. This location is writable even when the program is installed under Program Files.

| Setting | Meaning | Starter value |
|---|---|---|
| `model_path` | YOLO checkpoint or Ultralytics model alias | `yolov8n.pt` |
| `confidence` | Minimum confidence threshold | `0.25` |
| `image_size` | Inference image size | `640` |
| `known_classes` | Accepted class names; all other predicted classes become unknown | `[]` |
| `output_directory` | Relative folder under user data, or an absolute path | `outputs` |
| `video_preview_interval` | Emit one preview every N frames | `12` |

The database, application log and annotated outputs are stored under:

`%LOCALAPPDATA%\MicroIntegratedObjectDetector\`

## 10. Installation and execution

### Requirements

- Windows 10 or Windows 11, 64-bit.
- Python 3.10 or 3.11 for source execution.
- Sufficient free disk space for PyTorch, OpenCV, model weights and output videos.
- A CPU-compatible PyTorch installation; compatible NVIDIA GPU/CUDA setup is optional.
- A model checkpoint. The starter alias may download on first use; an offline machine needs a local `.pt` file.

### Source setup

Run:

```powershell
setup_windows.bat
run_windows.bat
```

Or install manually with `requirements.txt` and execute `python main.py`.

### EXE build

On Windows, with the desired checkpoint copied into `weights/`:

```powershell
build_windows.bat
```

PyInstaller creates:

`dist\MicroIntegratedObjectDetector\MicroIntegratedObjectDetector.exe`

The build is an **onedir** distribution, not a single-file executable. This is usually more reliable for applications that bundle PyTorch, Ultralytics and Qt plugins. Test the full output directory on a clean Windows machine.

### Installer build

Install Inno Setup and compile `setup.iss`. The installer collects the files from `dist\MicroIntegratedObjectDetector\` and creates a Start Menu shortcut, with an optional desktop shortcut.

## 11. Error handling and operational behavior

- Unsupported or unreadable files cause a clear UI error.
- A missing model/dependency produces a visible error message.
- Model inference runs in a background thread.
- Video capture/writer resources are released in a `finally` block.
- Annotated output write failures are reported.
- SQLite errors are caught and shown rather than silently ignored.
- The database uses a foreign key from class details to the parent detection record.

Logs are written to `application.log` in the app-data directory.

## 12. Testing and acceptance checklist

### Automated checks

```powershell
python -m compileall app scripts main.py
pip install -r requirements-dev.txt
pytest -q
```

The included automated test verifies database record and class-detail persistence. It does not replace model validation or UI acceptance testing.

### Manual acceptance checklist

- [ ] App starts on a clean Windows 10/11 64-bit environment.
- [ ] Company logo appears in the header.
- [ ] Upload Image previews each supported image type.
- [ ] Upload Video previews a frame from each supported video type.
- [ ] Detect displays bounding boxes and labels for representative images.
- [ ] Detect processes every frame of a representative video and writes a playable output video.
- [ ] Output shows total, class-wise and unknown counts.
- [ ] Counts match manually reviewed ground truth for the validation sample.
- [ ] Send to Server saves the record in SQLite.
- [ ] Application can restart and still read the database history through a database browser or query.
- [ ] Missing/corrupt model and invalid input errors are understandable.
- [ ] Inference works with network disabled after the model checkpoint is locally available.
- [ ] EXE runs outside the development environment.
- [ ] Installer installs and uninstalls cleanly.

## 13. Known gaps requiring company input

1. **Company data:** not supplied with the task description; therefore no company-specific training/validation was performed.
2. **Final model:** the starter `yolov8n.pt` is not a substitute for the company's approved production model.
3. **Unknown object definition:** the current implementation uses an allow-list rule, not open-set recognition.
4. **Remote server:** no endpoint, payload format, security requirement or authentication details were supplied. The button currently saves locally as required by the database section.
5. **Video counting:** counts are frame-level instances. Unique physical-object counting requires tracking and a separate acceptance definition.
6. **Windows binaries:** the EXE and installer must be built/tested on Windows; they are not fabricated in this source bundle.

These are not hidden assumptions: they must be resolved with the company before describing the final deliverable as production-ready.

## 14. Third-party licensing — review before private/company deployment

This implementation uses the Ultralytics Python package and YOLO model checkpoints. Ultralytics' current licensing guidance describes AGPL-3.0 and Enterprise licensing options and says proprietary/internal business applications and commercial deployments may require an Enterprise license unless the full project is released under AGPL-3.0 in compliance with its terms. This can affect whether the company can keep the desktop application private. The company should review the official terms and obtain any required permission before using a YOLO-based build for internal or commercial purposes: https://www.ultralytics.com/license

Also review redistribution terms for PySide6/Qt, OpenCV, PyTorch and their bundled dependencies. `THIRD_PARTY_NOTICES.md` lists starting points. This is not legal advice.

## 15. Source code map

| File | Responsibility |
|---|---|
| `main.py` | Root launcher |
| `app/main.py` | QApplication and startup handling |
| `app/config.py` | Config, resource and writable data paths |
| `app/gui/main_window.py` | Desktop UI and user interactions |
| `app/workers/detection_worker.py` | Background task and Qt signals |
| `app/services/detector.py` | YOLO model loading, inference, labels and output media |
| `app/services/database.py` | SQLite initialization and persistence |
| `database/schema.sql` | Database schema |
| `scripts/train_custom_model.py` | Fine-tune and copy best model weights |
| `setup_windows.bat` | Create environment and install dependencies |
| `run_windows.bat` | Launch application from source |
| `build_windows.bat` | PyInstaller EXE distribution build |
| `setup.iss` | Inno Setup installer recipe |

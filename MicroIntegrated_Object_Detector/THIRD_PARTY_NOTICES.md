# Third-party components and license review

This project uses the following third-party components at runtime:

- **Ultralytics** (`ultralytics` Python package and YOLO model weights). Ultralytics states that its YOLO code/models are offered under AGPL-3.0 or a commercial Enterprise license. Its licensing guidance says private/internal business applications, proprietary software and commercial deployment may require an Enterprise license unless the full project is released in compliance with AGPL-3.0. Review the current official terms before distributing this application to a company or deploying it in a private/commercial environment: https://www.ultralytics.com/license
- **PySide6 / Qt for Python** — review the applicable Qt for Python licensing terms for the selected distribution model: https://www.qt.io/licensing/
- **OpenCV** — review the license and notices for the particular OpenCV binaries bundled in the final build: https://opencv.org/license/
- **PyTorch** — review the license and notices for the particular PyTorch build bundled in the final build: https://github.com/pytorch/pytorch/blob/main/LICENSE

This file is an engineering handover notice, not legal advice. The final distributor is responsible for checking all direct and transitive dependency licenses, model-weight terms, notices and redistribution obligations. A `pip freeze` / software bill of materials should be captured for the final Windows build.

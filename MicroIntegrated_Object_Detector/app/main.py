"""Application entry point."""
from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox

from app.config import app_data_dir, load_config
from app.gui.main_window import MainWindow
from app.services.database import DatabaseManager


def main() -> int:
    log_path = app_data_dir() / "application.log"
    logging.basicConfig(
        filename=log_path, level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    app = QApplication([])
    app.setApplicationName("Micro Integrated AI Object Detection")
    app.setOrganizationName("Micro Integrated Semiconductor Systems Pvt. Ltd.")

    try:
        config = load_config()
        database = DatabaseManager()
        window = MainWindow(config, database)
        window.show()
        return app.exec()
    except Exception as exc:
        logging.exception("Application startup failed")
        QMessageBox.critical(None, "Application startup error", str(exc))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

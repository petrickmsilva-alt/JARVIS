from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QLockFile, QStandardPaths
from PySide6.QtWidgets import QApplication

from interface.views.main_window import MainWindow


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("JARVIS")
    app.setOrganizationName("Brobond")

    lock_dir = Path(
        QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppLocalDataLocation
        )
    )
    lock_dir.mkdir(parents=True, exist_ok=True)
    instance_lock = QLockFile(str(lock_dir / "instance.lock"))
    if not instance_lock.tryLock(0):
        return 0

    window = MainWindow()
    window.show()
    if "--background" in sys.argv and window.tray:
        window.hide()

    try:
        return app.exec()
    finally:
        instance_lock.unlock()

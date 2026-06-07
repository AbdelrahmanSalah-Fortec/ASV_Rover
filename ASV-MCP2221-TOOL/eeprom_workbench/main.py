"""
main.py

Application entry point for ASV EEPROM Workbench.

Responsibilities:
* Configure rotating file logging
* Create QApplication and MainWindow
* Run the Qt event loop

Does NOT:
* Wire tabs, services, or hardware (see gui.main_window)
* Load JSON definitions directly

Depends on:
* gui.main_window.MainWindow
* utils.logger.configure_logging

Used by:
* Repository root main.py launcher
* PyInstaller executable entry
"""

from __future__ import annotations

from pathlib import Path
import sys

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from eeprom_workbench.gui.main_window import MainWindow
from eeprom_workbench.utils.logger import configure_logging


def main() -> int:
    """Start the ASV EEPROM Workbench application."""
    configure_logging()
    app = QApplication(sys.argv)
    app.setApplicationName("ASV EEPROM Workbench")
    app.setApplicationVersion("1.0")
    icon_path = (
    Path(__file__).resolve().parent.parent
    / "eeprom_workbench"
    / "assets"
    / "icons"
    / "app_icon.ico"
    )
    print(icon_path)
    print(icon_path.exists())
    app.setWindowIcon(QIcon(str(icon_path)))
    window = MainWindow()
    window.show()
    return app.exec()

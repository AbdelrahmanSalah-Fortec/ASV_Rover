"""
settings_tab.py

Settings tab — persist user preferences to settings.json.

Responsibilities:
* Edit theme, I2C speed label, logging level, export folder, programmer plugin
* Save via ProjectService; trigger programmer switch and theme refresh

Does NOT:
* Modify device_definitions or profiles (use Reload Configuration)

Depends on:
* MainWindow, ProjectService, ProgrammerRegistry

Used by:
* MainWindow tab factory (key: settings)
"""

from __future__ import annotations

from PySide6.QtWidgets import QCheckBox, QComboBox, QFileDialog, QGridLayout, QGroupBox, QLabel, QLineEdit, QPushButton, QWidget

from eeprom_workbench.drivers.registry import ProgrammerRegistry


class SettingsTab(QWidget):
    """Application settings editor."""

    def __init__(self, window) -> None:
        super().__init__()
        self.window = window
        self._build()
        self._load()

    def choose_folder(self) -> None:
        """Choose the default export folder."""
        folder = QFileDialog.getExistingDirectory(self, "Default Export Folder", self.folder.text())
        if folder:
            self.folder.setText(folder)

    def save(self) -> None:
        """Save settings to JSON."""
        previous_programmer = self.window.project_service.settings["programmer_plugin"]
        self.window.project_service.settings.update(
            {
                "i2c_speed": self.speed.currentText(),
                "theme": self.theme.currentText(),
                "logging_level": self.logging_level.currentText(),
                "auto_backup": self.auto_backup.isChecked(),
                "default_export_folder": self.folder.text() or ".",
                "programmer_plugin": self.programmer.currentText(),
            }
        )
        self.window.project_service.save()
        if self.programmer.currentText() != previous_programmer:
            self.window.select_programmer(self.programmer.currentText())
        # Apply theme immediately after saving settings
        try:
            apply_theme = getattr(self.window, "_apply_theme", None)
            if callable(apply_theme):
                apply_theme()
        except Exception:
            pass
        self.window.set_status("Settings saved", 100, 100)

    def _load(self) -> None:
        settings = self.window.project_service.settings
        self.speed.setCurrentText(settings["i2c_speed"])
        self.theme.setCurrentText(settings["theme"])
        self.logging_level.setCurrentText(settings["logging_level"])
        self.auto_backup.setChecked(bool(settings["auto_backup"]))
        self.folder.setText(settings["default_export_folder"])
        self.programmer.setCurrentText(settings["programmer_plugin"])

    def _build(self) -> None:
        root = QGridLayout(self)
        box = QGroupBox("Settings")
        grid = QGridLayout(box)
        self.speed = QComboBox()
        self.speed.addItems(["100 kHz", "400 kHz"])
        self.theme = QComboBox()
        self.theme.addItems(["Light", "Dark"])
        self.logging_level = QComboBox()
        self.logging_level.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        self.programmer = QComboBox()
        self.programmer.addItems(ProgrammerRegistry.keys())
        self.folder = QLineEdit()
        self.auto_backup = QCheckBox("Auto Backup")
        grid.addWidget(QLabel("I2C Speed:"), 0, 0)
        grid.addWidget(self.speed, 0, 1)
        grid.addWidget(QLabel("Default Export Folder:"), 1, 0)
        grid.addWidget(self.folder, 1, 1)
        grid.addWidget(QPushButton("Browse", clicked=self.choose_folder), 1, 2)
        grid.addWidget(QLabel("Theme:"), 2, 0)
        grid.addWidget(self.theme, 2, 1)
        grid.addWidget(QLabel("Logging Level:"), 3, 0)
        grid.addWidget(self.logging_level, 3, 1)
        grid.addWidget(QLabel("Programmer Plugin:"), 4, 0)
        grid.addWidget(self.programmer, 4, 1)
        grid.addWidget(self.auto_backup, 5, 1)
        save = QPushButton("Save Settings", clicked=self.save)
        save.setObjectName("primary")
        grid.addWidget(save, 7, 1)
        root.addWidget(box, 0, 0)
        root.setColumnStretch(1, 1)
        root.setRowStretch(1, 1)

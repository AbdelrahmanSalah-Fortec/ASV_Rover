"""
project_service.py

Persist application settings and recent file list to settings.json.

Responsibilities:
* Load/save theme, I2C speed label, logging level, programmer plugin
* Track active_profile key and default export folder

Does NOT:
* Load device_definitions or profiles JSON (see DefinitionLoader)

Depends on:
* json, pathlib

Used by:
* MainWindow, SettingsTab
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ProjectService:
    """Persist application settings and recent files."""

    def __init__(self, path: str | Path = "settings.json") -> None:
        self.path = Path(path)
        self.settings: dict[str, Any] = {
            "i2c_speed": "100 kHz",
            "theme": "Light",
            "logging_level": "INFO",
            "auto_backup": True,
            "default_export_folder": ".",
            "recent_files": [],
            "programmer_plugin": "mcp2221",
            "active_profile": "",
        }
        self.load()

    def load(self) -> None:
        """Load JSON settings if present."""
        if self.path.exists():
            self.settings.update(json.loads(self.path.read_text(encoding="utf-8")))

    def save(self) -> None:
        """Save JSON settings."""
        self.path.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")

    def add_recent_file(self, path: str | Path) -> None:
        """Record a recent file path."""
        recent = [str(path), *[p for p in self.settings["recent_files"] if p != str(path)]]
        self.settings["recent_files"] = recent[:10]
        self.save()

"""
loader.py

Load device definitions and profiles from JSON directories.

Responsibilities:
* Scan device_definitions/*.json and profiles/*.json
* Parse into DeviceDefinition and ProfileDefinition instances
* Hot-reload support via MainWindow.reload_configuration

Does NOT:
* Persist user settings (see ProjectService)
* Validate hardware presence

Depends on:
* config.definitions

Used by:
* MainWindow at startup and on Reload Configuration
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TypeVar

from eeprom_workbench.config.definitions import DeviceDefinition, ProfileDefinition

T = TypeVar("T")


class DefinitionLoader:
    """Load device definitions and profiles from JSON folders."""

    def __init__(self, device_dir: str | Path = "device_definitions", profile_dir: str | Path = "profiles") -> None:
        self.device_dir = Path(device_dir)
        self.profile_dir = Path(profile_dir)

    def load_devices(self) -> dict[str, DeviceDefinition]:
        """Load all device definitions."""
        return {definition.key: definition for definition in self._load_many(self.device_dir, DeviceDefinition.from_dict)}

    def load_profiles(self) -> dict[str, ProfileDefinition]:
        """Load all structured profiles."""
        return {definition.key: definition for definition in self._load_many(self.profile_dir, ProfileDefinition.from_dict)}

    def _load_many(self, folder: Path, factory) -> list[T]:
        folder.mkdir(exist_ok=True)
        definitions: list[T] = []
        for path in sorted(folder.glob("*.json")):
            payload = json.loads(path.read_text(encoding="utf-8"))
            definitions.append(factory(payload))
        return definitions

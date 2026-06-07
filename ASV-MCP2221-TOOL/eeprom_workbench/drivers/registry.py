"""
registry.py

Factory for programmer driver plugins.

Responsibilities:
* Map plugin keys (e.g. mcp2221) to ProgrammerDriver subclasses
* create() and keys() for settings UI and MainWindow

Does NOT:
* Connect hardware (driver.connect called from GUI)

Depends on:
* drivers.base, drivers.mcp2221.driver

Used by:
* MainWindow, SettingsTab
"""

from __future__ import annotations

from eeprom_workbench.drivers.base import ProgrammerDriver
from eeprom_workbench.drivers.mcp2221.driver import MCP2221Driver


class ProgrammerRegistry:
    """Instantiate programmer plugins by key."""

    _plugins: dict[str, type[ProgrammerDriver]] = {
        "mcp2221": MCP2221Driver,
    }

    @classmethod
    def create(cls, key: str) -> ProgrammerDriver:
        """Create a programmer plugin."""
        if key not in cls._plugins:
            raise KeyError(f"Unknown programmer plugin: {key}")
        return cls._plugins[key]()

    @classmethod
    def keys(cls) -> list[str]:
        """Return available plugin keys."""
        return sorted(cls._plugins)

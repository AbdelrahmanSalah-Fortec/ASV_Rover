"""
tabs.py

Static registry of main-window tab metadata.

Responsibilities:
* Define tab key, title, and logical service name for each view
* APP_TABS ordering drives QTabWidget construction

Does NOT:
* Instantiate QWidget subclasses (see MainWindow._build_tabs factories)

Depends on:
* dataclasses

Used by:
* MainWindow._build_tabs
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TabDefinition:
    """UI tab definition."""

    key: str
    title: str
    service: str


APP_TABS = [
    TabDefinition("device", "Device", "programmer_manager"),
    TabDefinition("programmer", "EEPROM", "eeprom_operations"),
    TabDefinition("hex_editor", "Hex Editor", "image_editor"),
    TabDefinition("production", "Production", "production_flow"),
    TabDefinition("settings", "Settings", "settings"),
]

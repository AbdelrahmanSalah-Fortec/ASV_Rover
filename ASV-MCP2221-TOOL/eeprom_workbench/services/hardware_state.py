"""
hardware_state.py

Centralized connection and I2C scan state (observable model).

Responsibilities:
* Track programmer connected flag
* Store last scan results and active EEPROM label
* Emit device_connected, device_disconnected, scan_cleared, scan_completed

Does NOT:
* Perform bus scans (DeviceTab + ScanWorker update this object)
* Hold EEPROM byte data

Depends on:
* models.events.Observable

Used by:
* MainWindow, DeviceTab, ProgrammerTab, ToolsTab
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from eeprom_workbench.models.events import Observable


@dataclass
class HardwareState(Observable):
    """Single source of truth for hardware connection and scan state."""

    connected: bool = False
    detected_devices: list[tuple[int, str]] = field(default_factory=list)
    active_eeprom: str = ""
    last_scan: datetime | None = None

    def __post_init__(self) -> None:
        Observable.__init__(self)

    def set_connected(self, active_eeprom: str = "") -> None:
        """Set the programmer connected state."""
        self.connected = True
        self.active_eeprom = active_eeprom
        self.notify("device_connected", connected=True, active_eeprom=active_eeprom)

    def set_disconnected(self) -> None:
        """Clear all live hardware state after disconnect or failed connection."""
        self.connected = False
        self.detected_devices.clear()
        self.active_eeprom = ""
        self.last_scan = None
        self.notify("device_disconnected", connected=False)

    def clear_scan_results(self) -> None:
        """Clear cached scan results before a fresh scan."""
        self.detected_devices.clear()
        self.last_scan = None
        self.notify("scan_cleared")

    def set_scan_results(self, devices: list[tuple[int, str]]) -> None:
        """Store fresh scan results."""
        self.detected_devices = list(devices)
        self.last_scan = datetime.now()
        self.active_eeprom = devices[0][1] if devices else ""
        self.notify("scan_completed", devices=self.detected_devices, active_eeprom=self.active_eeprom)

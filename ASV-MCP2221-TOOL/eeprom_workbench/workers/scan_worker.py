"""
scan_worker.py

Background thread wrapper for I2C bus scan.

Responsibilities:
* Run I2CScanner.scan off the GUI thread

Does NOT:
* Update QTableWidget (DeviceTab slot applies results)

Depends on:
* hardware.i2c_scanner, workers.base_worker

Used by:
* DeviceTab.scan_bus
"""

from __future__ import annotations

from eeprom_workbench.hardware.i2c_scanner import I2CScanner
from eeprom_workbench.workers.base_worker import WorkerThread


class ScanWorker(WorkerThread):
    """Scan I2C devices on a background thread."""

    def __init__(self, scanner: I2CScanner) -> None:
        super().__init__(lambda progress: scanner.scan())

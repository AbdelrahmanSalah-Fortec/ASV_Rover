"""
eeprom_service.py

Application service for high-level EEPROM operations.

Responsibilities:
* Read EEPROM (returns bytes; does not mutate EEPROMImage)
* Write EEPROM from explicit bytes or image snapshot
* Erase EEPROM and return fill pattern for GUI to apply
* Backup read to timestamped .bin file

Does NOT:
* Access UI widgets
* Import Qt
* Open MCP2221 directly (uses injected EEPROMDevice)

Depends on:
* EEPROMDevice plugin, EEPROMImage reference, ProgressCallback

Used by:
* Worker threads, ProgrammerTab, ToolsTab production flow
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

from eeprom_workbench.hardware.eeprom_base import ProgressCallback
from eeprom_workbench.models.eeprom_image import EEPROMImage
from eeprom_workbench.models.operation_result import OperationResult

LOGGER = logging.getLogger(__name__)


class EEPROMService:
    """
    Coordinate high-level EEPROM operations.

    The image reference is used for default write payload and erase fill value;
    read() intentionally does not call image.replace — GUI applies OperationResult.data.
    """

    def __init__(self, eeprom, image: EEPROMImage) -> None:
        self.eeprom = eeprom
        self.image = image

    def read(self, progress: ProgressCallback | None = None) -> OperationResult:
        """Read EEPROM bytes without mutating the GUI-owned image model."""
        data = self.eeprom.read_full(progress)
        LOGGER.info("Read EEPROM: %s bytes", len(data))
        return OperationResult(True, "EEPROM read completed", data=data)

    def write(self, data: bytes | None = None, progress: ProgressCallback | None = None) -> OperationResult:
        """Write a byte snapshot to EEPROM."""
        payload = data if data is not None else bytes(self.image.data)
        self.eeprom.write_full(payload, progress)
        LOGGER.info("Wrote EEPROM image")
        return OperationResult(True, "EEPROM write completed")

    def erase(self, progress: ProgressCallback | None = None) -> OperationResult:
        """Erase EEPROM and update current image."""
        self.eeprom.erase(progress)
        data = bytes([self.image.fill_value] * self.image.size)
        return OperationResult(True, "EEPROM erase completed", data=data)

    def backup(self, folder: str | Path = ".") -> OperationResult:
        """Read and save EEPROM to an automatic backup file."""
        data = self.eeprom.read_full()
        backup_dir = Path("backups")
        backup_dir.mkdir(parents=True, exist_ok=True)
        path = backup_dir / f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.bin"
        path.write_bytes(data)
        return OperationResult(True, f"Backup saved to {path}", data=data)

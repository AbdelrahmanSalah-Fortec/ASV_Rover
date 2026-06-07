"""
base.py

Abstract contract for EEPROM device plugins.

Responsibilities:
* Define scan, read_full, write_full, erase, verify for a configured part
* Accept progress callbacks for worker UI updates

Does NOT:
* Access Qt or settings files

Depends on:
* hardware.eeprom_base.ProgressCallback, models.operation_result

Used by:
* devices.registry, devices.generic_i2c_eeprom
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from eeprom_workbench.hardware.eeprom_base import ProgressCallback
from eeprom_workbench.models.operation_result import Difference


class EEPROMDevice(ABC):
    """Base class for EEPROM device plugins."""

    @abstractmethod
    def scan(self) -> list[int]:
        """Return detected EEPROM block addresses."""

    @abstractmethod
    def read_full(self, progress: ProgressCallback | None = None) -> bytes:
        """Read the complete EEPROM."""

    @abstractmethod
    def write_full(self, data: bytes, progress: ProgressCallback | None = None) -> None:
        """Write the complete EEPROM."""

    @abstractmethod
    def erase(self, progress: ProgressCallback | None = None) -> None:
        """Erase the EEPROM."""

    @abstractmethod
    def verify(self, expected: bytes, progress: ProgressCallback | None = None) -> list[Difference]:
        """Compare EEPROM contents with expected bytes."""

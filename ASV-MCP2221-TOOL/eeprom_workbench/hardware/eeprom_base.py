"""
eeprom_base.py

Legacy EEPROM contract and progress callback type alias.

Responsibilities:
* ProgressCallback — (done, total, message) for worker progress signals
* EEPROMBase — page-oriented abstract API (superseded by devices.EEPROMDevice)

Does NOT:
* Implement I2C (see drivers and devices packages)

Depends on:
* abc, collections.abc

Used by:
* devices.base, services.eeprom_service (ProgressCallback only)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable


ProgressCallback = Callable[[int, int, str], None]


class EEPROMBase(ABC):
    """Base class for EEPROM devices."""

    @abstractmethod
    def scan(self) -> list[int]:
        """Return detected EEPROM block addresses."""

    @abstractmethod
    def read_page(self, block_address: int, offset: int, length: int) -> bytes:
        """Read a page fragment."""

    @abstractmethod
    def write_page(self, block_address: int, offset: int, data: bytes) -> None:
        """Write one EEPROM page."""

    @abstractmethod
    def read_full(self, progress: ProgressCallback | None = None) -> bytes:
        """Read the full EEPROM."""

    @abstractmethod
    def write_full(self, data: bytes, progress: ProgressCallback | None = None) -> None:
        """Write the full EEPROM."""

    @abstractmethod
    def erase(self, progress: ProgressCallback | None = None) -> None:
        """Erase the EEPROM."""

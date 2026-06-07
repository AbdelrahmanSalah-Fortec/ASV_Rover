"""
base.py

Abstract contract for programmer (bus adapter) plugins.

Responsibilities:
* Define connect/disconnect, scan, read, write, configure_device
* Document expected behavior for MCP2221 and future programmers

Does NOT:
* Import Blinka or USB libraries (implementations do lazy import)
* Know about profiles or EEPROMImage

Depends on:
* config.definitions.DeviceDefinition, models.device_info

Used by:
* drivers.registry, drivers.mcp2221, devices.generic_i2c_eeprom
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from eeprom_workbench.config.definitions import DeviceDefinition
from eeprom_workbench.models.device_info import DeviceInfo


class ProgrammerDriver(ABC):
    """Base class for hardware programmer plugins."""

    @abstractmethod
    def connect(self) -> DeviceInfo:
        """Connect to the programmer."""

    @abstractmethod
    def disconnect(self) -> None:
        """Disconnect from the programmer."""

    @abstractmethod
    def is_connected(self) -> bool:
        """Return connection state."""

    @abstractmethod
    def get_device_info(self) -> DeviceInfo:
        """Return programmer information."""

    @abstractmethod
    def configure_device(self, definition: DeviceDefinition) -> None:
        """Configure bus behavior for an EEPROM definition."""

    @abstractmethod
    def scan(self) -> list[int]:
        """Scan I2C addresses."""

    @abstractmethod
    def read(self, address: int, offset: int, length: int) -> bytes:
        """Read bytes from a bus address."""

    @abstractmethod
    def write(self, address: int, offset: int, data: bytes) -> None:
        """Write bytes to a bus address."""

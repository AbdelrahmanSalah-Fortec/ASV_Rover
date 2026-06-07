"""
driver.py

MCP2221 USB-to-I2C programmer plugin (Adafruit Blinka).

Responsibilities:
* Lazy-import board/busio with BLINKA_MCP2221=1
* Connect, scan, read, write on I2C with bus lock discipline
* Map linear offset to device address bytes via active DeviceDefinition

Does NOT:
* Implement EEPROM paging (devices.generic_i2c_eeprom)
* Update GUI or EEPROMImage

Depends on:
* adafruit-blinka (runtime), hardware.errors, config.definitions

Used by:
* ProgrammerRegistry, EEPROMDeviceRegistry via GenericI2CEEPROM
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any

from eeprom_workbench.config.definitions import DeviceDefinition
from eeprom_workbench.drivers.base import ProgrammerDriver
from eeprom_workbench.hardware.errors import HardwareConnectionError
from eeprom_workbench.models.device_info import DeviceInfo

LOGGER = logging.getLogger(__name__)


class MCP2221Driver(ProgrammerDriver):
    """MCP2221 programmer wrapper for live hardware access."""

    plugin_key = "mcp2221"
    plugin_name = "MCP2221"

    def __init__(self) -> None:
        self._connected = False
        self._i2c: Any | None = None
        self._definition: DeviceDefinition | None = None

    def configure_device(self, definition: DeviceDefinition) -> None:
        """Configure active EEPROM geometry for bus math."""
        self._definition = definition

    def connect(self) -> DeviceInfo:
        """Connect to MCP2221 hardware."""
        try:
            # Blinka selects MCP2221 backend via environment before board import.
            os.environ.setdefault("BLINKA_MCP2221", "1")
            import board  # type: ignore
            import busio  # type: ignore

            self._i2c = busio.I2C(board.SCL, board.SDA)
            self._validate_hardware_bus()
            firmware = "Detected"
            serial = "Hardware"
        except Exception as exc:  # pragma: no cover - hardware dependent
            self._i2c = None
            self._connected = False
            LOGGER.error("Programmer hardware initialization failed: %s", exc)
            raise HardwareConnectionError(str(exc)) from exc
        self._connected = True
        return DeviceInfo(connected=True, device=self.plugin_name, firmware=firmware, serial_number=serial)

    def disconnect(self) -> None:
        """Disconnect from the adapter."""
        self._connected = False
        self._i2c = None

    def is_connected(self) -> bool:
        """Return current connection state."""
        return self._connected

    def get_device_info(self) -> DeviceInfo:
        """Return current device information."""
        firmware = "Detected"
        return DeviceInfo(connected=self._connected, device=self.plugin_name, firmware=firmware)

    def scan(self) -> list[int]:
        """Scan I2C addresses."""
        self._require_connection()
        while not self._i2c.try_lock():  # pragma: no cover
            time.sleep(0.01)
        try:  # pragma: no cover
            return list(self._i2c.scan())
        finally:
            self._i2c.unlock()

    def read(self, address: int, offset: int, length: int) -> bytes:
        """Read bytes from an I2C EEPROM block."""
        self._require_connection()
        result = bytearray(length)
        # busio I2C is not thread-safe; always pair try_lock with unlock.
        while not self._i2c.try_lock():  # pragma: no cover
            time.sleep(0.01)
        try:  # pragma: no cover
            self._i2c.writeto_then_readfrom(address, self._offset_bytes(offset), result)
            return bytes(result)
        finally:
            self._i2c.unlock()

    def write(self, address: int, offset: int, data: bytes) -> None:
        """Write bytes to an I2C EEPROM block."""
        self._require_connection()
        while not self._i2c.try_lock():  # pragma: no cover
            time.sleep(0.01)
        try:  # pragma: no cover
            self._i2c.writeto(address, self._offset_bytes(offset) + data)
        finally:
            self._i2c.unlock()

    def _require_connection(self) -> None:
        if not self._connected:
            raise RuntimeError("Programmer is not connected")

    def _require_definition(self) -> DeviceDefinition:
        if self._definition is None:
            raise RuntimeError("No EEPROM definition is configured")
        return self._definition

    def _block_base(self, address: int) -> int:
        definition = self._require_definition()
        if address not in definition.addresses:
            raise ValueError(f"Address is not part of active device definition: 0x{address:02X}")
        return definition.addresses.index(address) * definition.block_size

    def _offset_bytes(self, offset: int) -> bytes:
        definition = self._require_definition()
        # AT24C16+ may use two-byte word address; default single byte for smaller parts.
        width = int(definition.metadata.get("address_width", 1))
        return offset.to_bytes(width, "big")

    def _validate_hardware_bus(self) -> None:
        """Exercise the I2C bus so connect only succeeds for usable hardware."""
        if self._i2c is None:
            raise HardwareConnectionError("I2C bus was not initialized")
        locked = False
        for _ in range(50):  # pragma: no cover - hardware dependent
            if self._i2c.try_lock():
                locked = True
                break
            time.sleep(0.01)
        if not locked:
            raise HardwareConnectionError("Unable to acquire I2C bus lock")
        try:
            self._i2c.scan()
        finally:
            self._i2c.unlock()

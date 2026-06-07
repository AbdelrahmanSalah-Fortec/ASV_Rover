"""
generic_i2c_eeprom.py

JSON-parameterized I2C EEPROM device plugin.

Responsibilities:
* Page-by-page read/write respecting page_size and block_size
* Write-cycle delay between pages (AT24C internal write time)
* Retry transient I2C errors per device definition
* Full-chip erase and byte verify

Does NOT:
* Access UI widgets
* Parse profile JSON

Depends on:
* ProgrammerDriver, DeviceDefinition

Used by:
* EEPROMDeviceRegistry (default plugin generic_i2c_eeprom)
"""

from __future__ import annotations

import logging
import time

from eeprom_workbench.config.definitions import DeviceDefinition
from eeprom_workbench.devices.base import EEPROMDevice
from eeprom_workbench.drivers.base import ProgrammerDriver
from eeprom_workbench.hardware.eeprom_base import ProgressCallback
from eeprom_workbench.models.operation_result import Difference

LOGGER = logging.getLogger(__name__)


class GenericI2CEEPROM(EEPROMDevice):
    """I2C EEPROM implementation fully parameterized by a device definition."""

    def __init__(self, programmer: ProgrammerDriver, definition: DeviceDefinition) -> None:
        self.programmer = programmer
        self.definition = definition
        self.programmer.configure_device(definition)

    def scan(self) -> list[int]:
        """Return detected block addresses for the active definition."""
        found = self.programmer.scan()
        return [address for address in self.definition.addresses if address in found]

    def read_full(self, progress: ProgressCallback | None = None) -> bytes:
        """Read the full EEPROM according to the JSON geometry."""
        result = bytearray()
        for block_address in self.definition.addresses:
            for offset in range(0, self.definition.block_size, self.definition.page_size):
                length = min(self.definition.page_size, self.definition.block_size - offset)
                result.extend(self._retry(lambda a=block_address, o=offset, l=length: self.programmer.read(a, o, l)))
                if progress:
                    progress(min(len(result), self.definition.size), self.definition.size, "Reading EEPROM")
        return bytes(result[: self.definition.size])

    def write_full(self, data: bytes, progress: ProgressCallback | None = None) -> None:
        """Write the full EEPROM according to the JSON geometry."""
        if len(data) != self.definition.size:
            raise ValueError(f"Image must be exactly {self.definition.size} bytes")
        written = 0
        for block_index, block_address in enumerate(self.definition.addresses):
            block_base = block_index * self.definition.block_size
            # EEPROM writes must not cross page boundaries; loop steps by page_size.
            for offset in range(0, self.definition.block_size, self.definition.page_size):
                absolute = block_base + offset
                page = data[absolute : absolute + self.definition.page_size]
                if not page:
                    continue
                self._retry(lambda a=block_address, o=offset, p=page: self.programmer.write(a, o, p))
                # AT24C devices need internal write cycle time before the next page.
                time.sleep(self.definition.write_delay_ms / 1000)
                written += len(page)
                if progress:
                    progress(min(written, self.definition.size), self.definition.size, "Writing EEPROM")

    def erase(self, progress: ProgressCallback | None = None) -> None:
        """Erase the EEPROM with the configured erase value."""
        self.write_full(bytes([self.definition.erase_value] * self.definition.size), progress)

    def verify(self, expected: bytes, progress: ProgressCallback | None = None) -> list[Difference]:
        """Compare EEPROM contents to expected bytes."""
        actual = self.read_full(progress)
        return [
            Difference(index, exp, got)
            for index, (exp, got) in enumerate(zip(expected, actual, strict=True))
            if exp != got
        ]

    def _retry(self, action):
        last_error: Exception | None = None
        for attempt in range(1, self.definition.retries + 1):
            try:
                return action()
            except Exception as exc:
                last_error = exc
                LOGGER.warning("EEPROM operation failed on attempt %s/%s: %s", attempt, self.definition.retries, exc)
                time.sleep(0.02 * attempt)
        raise RuntimeError(f"EEPROM communication failed after {self.definition.retries} retries: {last_error}")

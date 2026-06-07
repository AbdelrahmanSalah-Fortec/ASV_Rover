"""
i2c_scanner.py

Label raw I2C scan results using loaded device definitions.

Responsibilities:
* Invoke ProgrammerDriver.scan()
* Map each 7-bit address to known display_name when address matches definition

Does NOT:
* Update UI tables (ScanWorker returns data to DeviceTab on GUI thread)
* Store persistent state (HardwareState owns scan cache)

Depends on:
* drivers.base.ProgrammerDriver, config.definitions.DeviceDefinition

Used by:
* MainWindow (owns instance), ScanWorker
"""

from __future__ import annotations

from eeprom_workbench.config.definitions import DeviceDefinition
from eeprom_workbench.drivers.base import ProgrammerDriver


class I2CScanner:
    """Scan I2C devices through the active programmer driver."""

    def __init__(self, driver: ProgrammerDriver, devices: dict[str, DeviceDefinition]) -> None:
        self.driver = driver
        self.devices = devices

    def scan(self) -> list[tuple[int, str]]:
        """Return address and detected device labels."""
        devices: list[tuple[int, str]] = []
        for address in self.driver.scan():
            matches = [definition.display_name for definition in self.devices.values() if address in definition.addresses]
            kind = ", ".join(matches) if matches else "I2C Device"
            devices.append((address, kind))
        return devices

"""
registry.py

Factory for EEPROM device plugins.

Responsibilities:
* Map JSON plugin keys to EEPROMDevice implementations
* create(programmer, definition) for MainWindow wiring

Does NOT:
* Parse JSON (device definition already loaded)

Depends on:
* devices.base, devices.generic_i2c_eeprom, drivers.base

Used by:
* MainWindow on startup, profile change, programmer change, reload
"""

from __future__ import annotations

from eeprom_workbench.config.definitions import DeviceDefinition
from eeprom_workbench.devices.base import EEPROMDevice
from eeprom_workbench.devices.generic_i2c_eeprom import GenericI2CEEPROM
from eeprom_workbench.drivers.base import ProgrammerDriver


class EEPROMDeviceRegistry:
    """Instantiate EEPROM device plugins by configured plugin key."""

    _plugins: dict[str, type[EEPROMDevice]] = {
        "generic_i2c_eeprom": GenericI2CEEPROM,
    }

    @classmethod
    def create(cls, programmer: ProgrammerDriver, definition: DeviceDefinition) -> EEPROMDevice:
        """Create the configured EEPROM device plugin."""
        plugin = cls._plugins.get(definition.plugin)
        if plugin is None:
            raise KeyError(f"Unknown EEPROM device plugin: {definition.plugin}")
        return plugin(programmer, definition)

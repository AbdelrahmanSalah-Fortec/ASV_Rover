"""
app_context.py

Shared runtime pointers to active device and profile definitions.

Responsibilities:
* Hold loaded devices and profiles dicts
* Switch active profile and derived active device
* Preserve keys across hot reload when possible

Does NOT:
* Store EEPROM bytes (see EEPROMImage)
* Manage USB connection (see HardwareState)

Depends on:
* config.definitions

Used by:
* MainWindow, all tabs via window.context
"""

from __future__ import annotations

from dataclasses import dataclass

from eeprom_workbench.config.definitions import DeviceDefinition, ProfileDefinition


@dataclass
class AppContext:
    """Active runtime configuration."""

    devices: dict[str, DeviceDefinition]
    profiles: dict[str, ProfileDefinition]
    active_device: DeviceDefinition
    active_profile: ProfileDefinition

    def reload(self, devices: dict[str, DeviceDefinition], profiles: dict[str, ProfileDefinition]) -> None:
        """Hot-load updated definitions while preserving active keys when possible."""
        self.devices = devices
        self.profiles = profiles
        self.active_device = devices.get(self.active_device.key, next(iter(devices.values())))
        self.active_profile = profiles.get(self.active_profile.key, next(iter(profiles.values())))

    def set_profile(self, key: str) -> None:
        """Select active profile and its linked device."""
        self.active_profile = self.profiles[key]
        self.active_device = self.devices[self.active_profile.device_key]

"""
device_info.py

Programmer identity metadata returned after connection.

Responsibilities:
* Hold connection flag, device name, firmware, serial, I2C speed label

Does NOT:
* Represent EEPROM chip geometry (see config.definitions.DeviceDefinition)

Depends on:
* dataclasses

Used by:
* ProgrammerDriver.connect / get_device_info
* DeviceTab display fields
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class DeviceInfo:
    """Programmer identity and connection metadata."""

    connected: bool = False
    device: str = "Programmer"
    vid: str = "0x04D8"
    pid: str = "0x00DD"
    firmware: str = "Unknown"
    serial_number: str = "Unknown"
    i2c_speed: str = "100 kHz"

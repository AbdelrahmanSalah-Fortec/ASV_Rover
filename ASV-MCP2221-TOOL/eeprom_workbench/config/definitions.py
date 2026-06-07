"""
definitions.py

Dataclasses for JSON-loaded device and profile configuration.

Responsibilities:
* DeviceDefinition — EEPROM size, paging, I2C addresses, plugin key
* ProfileDefinition — fields, production_steps, linked device_key
* ProfileFieldDefinition, ProductionStepDefinition, ProgrammerDefinition

Does NOT:
* Read files from disk (see config.loader)

Depends on:
* dataclasses

Used by:
* DefinitionLoader, AppContext, device plugins, GUI tabs
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class DeviceDefinition:
    """EEPROM device definition loaded from JSON."""

    key: str
    display_name: str
    family: str
    size: int
    page_size: int
    block_size: int
    addresses: list[int]
    write_delay_ms: int
    retries: int
    erase_value: int
    plugin: str
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "DeviceDefinition":
        """Create a device definition from JSON data."""
        return cls(
            key=str(payload["key"]),
            display_name=str(payload.get("display_name", payload["key"])),
            family=str(payload.get("family", "i2c_eeprom")),
            size=int(payload["size"]),
            page_size=int(payload["page_size"]),
            block_size=int(payload["block_size"]),
            addresses=[int(str(value), 0) for value in payload["addresses"]],
            write_delay_ms=int(payload.get("write_delay_ms", 10)),
            retries=int(payload.get("retries", 3)),
            erase_value=int(str(payload["erase_value"]), 0),
            plugin=str(payload.get("plugin", "generic_i2c_eeprom")),
            metadata=dict(payload.get("metadata", {})),
        )


@dataclass(slots=True)
class ProfileFieldDefinition:
    """Structured field definition loaded from a profile JSON file."""

    name: str
    address: int
    length: int
    data_type: str
    editable: bool = True

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ProfileFieldDefinition":
        """Create a profile field from JSON data."""
        return cls(
            name=str(payload["name"]),
            address=int(str(payload["address"]), 0),
            length=int(payload["length"]),
            data_type=str(payload.get("type", payload.get("data_type", "hex"))),
            editable=bool(payload.get("editable", True)),
        )


@dataclass(slots=True)
class ProductionStepDefinition:
    """Production flow step definition."""

    key: str
    label: str
    operation: str
    enabled: bool = True

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ProductionStepDefinition":
        """Create a production step from JSON data."""
        return cls(
            key=str(payload["key"]),
            label=str(payload.get("label", payload["key"])),
            operation=str(payload["operation"]),
            enabled=bool(payload.get("enabled", True)),
        )


@dataclass(slots=True)
class ProfileDefinition:
    """Structured EEPROM layout loaded from JSON."""

    key: str
    name: str
    device_key: str
    version: str
    description: str
    fields: list[ProfileFieldDefinition]
    production_steps: list[ProductionStepDefinition]
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ProfileDefinition":
        """Create a profile definition from JSON data."""
        return cls(
            key=str(payload.get("key", payload["name"])),
            name=str(payload["name"]),
            device_key=str(payload["device_key"]),
            version=str(payload.get("version", "")),
            description=str(payload.get("description", "")),
            fields=[ProfileFieldDefinition.from_dict(item) for item in payload.get("fields", [])],
            production_steps=[ProductionStepDefinition.from_dict(item) for item in payload.get("production_steps", [])],
            metadata=dict(payload.get("metadata", {})),
        )


@dataclass(slots=True)
class ProgrammerDefinition:
    """Programmer plugin definition."""

    key: str
    display_name: str
    plugin: str
    enabled: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)

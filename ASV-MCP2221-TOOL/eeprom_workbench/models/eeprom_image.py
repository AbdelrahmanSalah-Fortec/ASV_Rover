"""
eeprom_image.py

In-memory EEPROM image — single source of truth for byte content.

Responsibilities:
* Hold fixed-size byte array aligned to active device definition
* Load/save BIN and Intel HEX
* Notify observers on replace, resize, per-byte edit, save
* Expose CRC32 over current data

Does NOT:
* Perform I2C or hardware access
* Import Qt widgets

Depends on:
* models.events.Observable
* utils.crc, utils.hex_utils

Used by:
* MainWindow (owns instance)
* FileService, EEPROMService (read-only snapshots / post-read updates via GUI)
* HexEditorTab, ProgrammerTab (via window.image)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from eeprom_workbench.models.events import Observable
from eeprom_workbench.utils.crc import crc32
from eeprom_workbench.utils.hex_utils import bytes_to_intel_hex, intel_hex_to_bytes


@dataclass
class EEPROMImage(Observable):
    """
    Mutable EEPROM image with fixed size validation.

    Thread ownership: GUI thread only for mutations. Workers return bytes;
    MainWindow or tabs call replace() on the main thread after completed signals.
    """

    size: int = 0
    data: bytearray = field(default_factory=bytearray)
    modified: bool = False
    fill_value: int = 0

    def __post_init__(self) -> None:
        Observable.__init__(self)
        if not self.data and self.size:
            self.data = bytearray([self.fill_value] * self.size)

    @property
    def crc32(self) -> int:
        """Return the CRC32 of the image data."""
        return crc32(self.data)

    def replace(self, data: bytes | bytearray) -> None:
        """Replace image content, padding short data with the configured fill value."""
        # Short files are padded with erase_value so verify/write size always matches device.size.
        if len(data) > self.size:
            raise ValueError(f"Image is {len(data)} bytes; expected at most {self.size} bytes")
        self.data = bytearray(data) + bytearray([self.fill_value] * (self.size - len(data)))
        self.modified = False
        self.notify("image_replaced", size=self.size)

    def resize(self, size: int, fill: int | None = None) -> None:
        """Resize the image for the active device definition."""
        if fill is not None:
            self.fill_value = fill
        self.size = size
        self.data = bytearray([self.fill_value] * size)
        self.modified = False
        self.notify("image_resized", size=size)

    def load_bin(self, path: str | Path) -> None:
        """Load a binary file into the image."""
        self.replace(Path(path).read_bytes())

    def save_bin(self, path: str | Path) -> None:
        """Save the image as a binary file."""
        Path(path).write_bytes(bytes(self.data))
        self.modified = False
        self.notify("image_saved", path=str(path))

    def load_hex(self, path: str | Path) -> None:
        """Load an Intel HEX file into the image."""
        self.replace(intel_hex_to_bytes(Path(path).read_text(encoding="utf-8"), self.size, self.fill_value))

    def save_hex(self, path: str | Path) -> None:
        """Save the image as Intel HEX."""
        Path(path).write_text(bytes_to_intel_hex(bytes(self.data)), encoding="utf-8")
        self.modified = False
        self.notify("image_saved", path=str(path))

    def get_byte(self, address: int) -> int:
        """Return a byte at an address."""
        self._validate_address(address)
        return self.data[address]

    def set_byte(self, address: int, value: int) -> None:
        """Set a byte at an address."""
        self._validate_address(address)
        if not 0 <= value <= 0xFF:
            raise ValueError("Byte value must be between 0x00 and 0xFF")
        self.data[address] = value
        self.modified = True
        self.notify("byte_changed", address=address, value=value)

    def _validate_address(self, address: int) -> None:
        if not 0 <= address < self.size:
            raise ValueError(f"Address out of range: 0x{address:04X}")

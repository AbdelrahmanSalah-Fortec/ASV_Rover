"""
file_service.py

Import and export EEPROM image files through EEPROMImage.

Responsibilities:
* BIN and Intel HEX load/save
* CSV export with address, hex, ASCII columns

Does NOT:
* Read hardware directly
* Manipulate Qt widgets

Depends on:
* models.eeprom_image.EEPROMImage

Used by:
* ProgrammerTab (post-read export), future file menu actions
"""

from __future__ import annotations

import csv
from pathlib import Path

from eeprom_workbench.models.eeprom_image import EEPROMImage


class FileService:
    """Read and write EEPROM image files."""

    def __init__(self, image: EEPROMImage) -> None:
        self.image = image

    def import_bin(self, path: str | Path) -> None:
        """Import a BIN file."""
        self.image.load_bin(path)

    def export_bin(self, path: str | Path) -> None:
        """Export a BIN file."""
        self.image.save_bin(path)

    def import_hex(self, path: str | Path) -> None:
        """Import an Intel HEX file."""
        self.image.load_hex(path)

    def export_hex(self, path: str | Path) -> None:
        """Export an Intel HEX file."""
        self.image.save_hex(path)

    def export_csv(self, path: str | Path) -> None:
        """Export image data as CSV."""
        with Path(path).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["Address", "Hex", "ASCII"])
            for address, value in enumerate(self.image.data):
                ascii_value = chr(value) if 32 <= value <= 126 else "."
                writer.writerow([f"0x{address:04X}", f"0x{value:02X}", ascii_value])

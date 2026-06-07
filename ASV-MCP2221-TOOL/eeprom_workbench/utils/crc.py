"""
crc.py

CRC32 helper for verification reports and image property.

Responsibilities:
* Return unsigned 32-bit CRC over byte buffers

Does NOT:
* Compare images (see VerificationService)

Depends on:
* binascii

Used by:
* models.eeprom_image, services.verification_service
"""

from __future__ import annotations

from binascii import crc32 as _crc32


def crc32(data: bytes | bytearray) -> int:
    """Return an unsigned CRC32 value."""
    return _crc32(bytes(data)) & 0xFFFFFFFF

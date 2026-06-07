"""
hex_utils.py

Intel HEX encoding/decoding and hex display helpers.

Responsibilities:
* bytes_to_intel_hex / intel_hex_to_bytes with fixed-size padding
* format_hex for UI address display

Does NOT:
* Touch EEPROMImage directly (called from EEPROMImage methods)

Depends on:
* stdlib only

Used by:
* models.eeprom_image, file export paths
"""

from __future__ import annotations


def format_hex(value: int, width: int = 2) -> str:
    """Format an integer as an uppercase hexadecimal byte/address."""
    return f"0x{value:0{width}X}"


def bytes_to_intel_hex(data: bytes, record_size: int = 16) -> str:
    """Encode bytes as Intel HEX records."""
    lines: list[str] = []
    for offset in range(0, len(data), record_size):
        chunk = data[offset : offset + record_size]
        record = bytearray([len(chunk), (offset >> 8) & 0xFF, offset & 0xFF, 0x00, *chunk])
        checksum = ((~sum(record) + 1) & 0xFF)
        lines.append(":" + "".join(f"{b:02X}" for b in record) + f"{checksum:02X}")
    lines.append(":00000001FF")
    return "\n".join(lines) + "\n"


def intel_hex_to_bytes(text: str, size: int, fill_value: int = 0) -> bytes:
    """Decode Intel HEX text into a fixed-size byte buffer."""
    data = bytearray([fill_value] * size)
    upper_base = 0
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if not line.startswith(":"):
            raise ValueError(f"Invalid Intel HEX line: {line}")
        payload = bytes.fromhex(line[1:])
        count, high, low, record_type = payload[:4]
        body = payload[4 : 4 + count]
        checksum = payload[4 + count]
        if ((sum(payload[: 4 + count]) + checksum) & 0xFF) != 0:
            raise ValueError(f"Invalid checksum in Intel HEX line: {line}")
        if record_type == 0x00:
            address = upper_base + ((high << 8) | low)
            end = min(address + count, size)
            if address < size:
                data[address:end] = body[: end - address]
        elif record_type == 0x01:
            break
        elif record_type == 0x04:
            upper_base = int.from_bytes(body, "big") << 16
    return bytes(data)

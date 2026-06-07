"""
verification_service.py

Byte-level verification and human-readable reports.

Responsibilities:
* Compare expected vs actual buffers (size + per-byte diff)
* Build CRC32 verification report text

Does NOT:
* Read EEPROM hardware (GUI or device plugin supplies actual bytes)
* Show dialogs

Depends on:
* models.operation_result, utils.crc

Used by:
* ProgrammerTab (file vs image), ToolsTab production verify step
"""

from __future__ import annotations

from eeprom_workbench.models.operation_result import Difference, OperationResult
from eeprom_workbench.utils.crc import crc32


class VerificationService:
    """Compare EEPROM images and generate reports."""

    @staticmethod
    def compare(expected: bytes, actual: bytes) -> OperationResult:
        """Compare two byte strings."""
        if len(expected) != len(actual):
            return OperationResult(False, f"Size mismatch: {len(expected)} vs {len(actual)} bytes")
        differences = [
            Difference(index, exp, got)
            for index, (exp, got) in enumerate(zip(expected, actual, strict=True))
            if exp != got
        ]
        if differences:
            return OperationResult(False, f"{len(differences)} differences found", differences=differences)
        return OperationResult(True, "PASS: no differences found")

    @staticmethod
    def report(expected: bytes, actual: bytes, result: OperationResult) -> str:
        """Build a text verification report."""
        lines = [
            "EEPROM Workbench Verification Report",
            f"Expected CRC32: 0x{crc32(expected):08X}",
            f"Actual CRC32:   0x{crc32(actual):08X}",
            f"Result: {'PASS' if result.success else 'FAIL'}",
            result.message,
        ]
        for diff in result.differences[:200]:
            lines.append(f"0x{diff.address:04X}: expected 0x{diff.expected:02X}, found 0x{diff.actual:02X}")
        return "\n".join(lines) + "\n"

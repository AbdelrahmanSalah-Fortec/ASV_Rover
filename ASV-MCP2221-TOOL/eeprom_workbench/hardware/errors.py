"""
errors.py

Hardware-layer exception types.

Responsibilities:
* HardwareConnectionError — programmer init or bus validation failure

Does NOT:
* Display GUI messages (DeviceTab catches and shows QMessageBox)

Depends on:
* None

Used by:
* MCP2221Driver.connect, DeviceTab.connect_device
"""

from __future__ import annotations


class HardwareConnectionError(RuntimeError):
    """Raised when a programmer cannot be initialized."""

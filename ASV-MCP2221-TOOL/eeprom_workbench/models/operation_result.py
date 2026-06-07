"""
operation_result.py

Structured outcomes for service and worker operations.

Responsibilities:
* OperationResult — success flag, message, optional data bytes, differences
* Difference — single-byte verify mismatch

Does NOT:
* Perform comparison logic (see VerificationService)

Depends on:
* dataclasses

Used by:
* EEPROMService, VerificationService, WorkerThread completed signal handlers
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Difference:
    """A byte-level verification difference."""

    address: int
    expected: int
    actual: int


@dataclass(slots=True)
class OperationResult:
    """Result returned by services and workers."""

    success: bool
    message: str
    data: bytes | None = None
    differences: list[Difference] = field(default_factory=list)

"""
read_worker.py

Background thread wrapper for EEPROMService.read.

Responsibilities:
* Invoke EEPROMService.read with progress on WorkerThread

Does NOT:
* Update EEPROMImage (caller applies OperationResult on GUI thread)

Note:
* Not currently wired in GUI; ProgrammerTab uses WorkerThread lambda instead.

Depends on:
* services.eeprom_service, workers.base_worker

Used by:
* Available for future tab refactors
"""

from __future__ import annotations

from eeprom_workbench.services.eeprom_service import EEPROMService
from eeprom_workbench.workers.base_worker import WorkerThread


class ReadWorker(WorkerThread):
    """Read EEPROM on a background thread."""

    def __init__(self, service: EEPROMService) -> None:
        super().__init__(lambda progress: service.read(progress))

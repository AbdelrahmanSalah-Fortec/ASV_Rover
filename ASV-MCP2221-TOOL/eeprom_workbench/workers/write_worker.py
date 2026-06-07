"""
write_worker.py

Background thread wrapper for EEPROMService.write.

Responsibilities:
* Write explicit byte snapshot captured before thread start

Does NOT:
* Read source files (ProgrammerTab loads image first)

Depends on:
* services.eeprom_service, workers.base_worker

Used by:
* ProgrammerTab.start_write
"""

from __future__ import annotations

from eeprom_workbench.services.eeprom_service import EEPROMService
from eeprom_workbench.workers.base_worker import WorkerThread


class WriteWorker(WorkerThread):
    """Write EEPROM on a background thread."""

    def __init__(self, service: EEPROMService, data: bytes) -> None:
        super().__init__(lambda progress: service.write(data=data, progress=progress))

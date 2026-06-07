"""
base_worker.py

Qt background thread primitive for blocking operations.

Responsibilities:
* Run a callable on QThread with progress callback injection
* Emit progress, completed, failed signals to GUI slots

Does NOT:
* Create widgets or show QMessageBox
* Mutate EEPROMImage (return data via OperationResult instead)

Depends on:
* PySide6.QtCore.QThread, Signal

Used by:
* ProgrammerTab, DeviceTab (via ScanWorker), ToolsTab, WriteWorker, ReadWorker
"""

from __future__ import annotations

import traceback
from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QThread, Signal


class WorkerThread(QThread):
    """
    Run a callable on a background Qt thread.

    Signals must be connected from GUI code; slots run on the main thread
    when using default Qt::AutoConnection across threads.
    """

    progress = Signal(int, int, str)
    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, action: Callable[..., Any]) -> None:
        super().__init__()
        self.action = action

    def run(self) -> None:
        """Execute the action and emit result signals."""
        try:
            result = self.action(self._emit_progress)
            self.completed.emit(result)
        except Exception as exc:
            self.failed.emit(f"{exc}\n{traceback.format_exc(limit=5)}")

    def _emit_progress(self, done: int, total: int, message: str) -> None:
        self.progress.emit(done, total, message)

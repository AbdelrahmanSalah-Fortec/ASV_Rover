"""
programmer_tab.py

EEPROM tab — read, write, erase, backup, and file verify.

Responsibilities:
* Start WorkerThread / WriteWorker for hardware operations
* Apply read/erase results to window.image on completed (main thread)
* File-vs-image verify via VerificationService (no worker)

Does NOT:
* Call programmer.read/write directly without worker (except verify uses image only)

Depends on:
* MainWindow, EEPROMService, FileService, VerificationService, workers

Used by:
* MainWindow tab factory (key: programmer)
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QGridLayout, QGroupBox, QLabel, QMessageBox, QPushButton, QProgressBar, QVBoxLayout, QWidget

from eeprom_workbench.services.verification_service import VerificationService
from eeprom_workbench.workers.base_worker import WorkerThread
from eeprom_workbench.workers.write_worker import WriteWorker


class ProgrammerTab(QWidget):
    """
    Read, write, erase, backup, and verify EEPROM.

    Thread ownership: worker emits completed; _completed mutates EEPROMImage.
    """

    def __init__(self, window) -> None:
        super().__init__()
        self.window = window
        self.worker: WorkerThread | None = None
        self._pending_export_path: str | None = None
        self._build()
        self.hardware_state_changed(None)

    def start_read(self) -> None:
        if not self._ensure_connected():
            return
        dialog = QFileDialog(self)
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dialog.setDefaultSuffix("hex")
        dialog.setNameFilters(["Intel HEX (*.hex)", "Binary (*.bin)", "CSV (*.csv)"])
        if dialog.exec() and dialog.selectedFiles():
            self._pending_export_path = dialog.selectedFiles()[0]
            self._start_worker(WorkerThread(lambda progress: self.window.eeprom_service.read(progress)))

    def start_write(self) -> None:
        if not self._ensure_connected():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Load File to Write", "", "EEPROM Files (*.bin *.hex);;Binary (*.bin);;Intel HEX (*.hex);;All Files (*)")
        if not path:
            return
        data = Path(path).read_bytes()
        if len(data) < self.window.image.size:
            data += bytes([self.window.image.fill_value] * (self.window.image.size - len(data)))
        data = data[: self.window.image.size]
        self.window.image.replace(data)
        self._start_worker(WriteWorker(self.window.eeprom_service, data))

    def start_erase(self) -> None:
        if not self._ensure_connected():
            return
        self._start_worker(WorkerThread(lambda progress: self.window.eeprom_service.erase(progress)))

    def start_backup(self) -> None:
        if not self._ensure_connected():
            return
        folder = Path(self.window.project_service.settings["default_export_folder"])
        self._start_worker(WorkerThread(lambda progress: self.window.eeprom_service.backup(folder)))

    def start_verify(self) -> None:
        if not self._ensure_connected():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Select File to Verify", "", "EEPROM Files (*.bin *.hex);;All Files (*)")
        if not path:
            return
        expected = Path(path).read_bytes()
        if len(expected) < self.window.image.size:
            expected += bytes([self.window.image.fill_value] * (self.window.image.size - len(expected)))
        expected = expected[: self.window.image.size]
        actual = bytes(self.window.image.data)
        result = VerificationService.compare(expected, actual)
        report = VerificationService.report(expected, actual, result)
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Information if result.success else QMessageBox.Icon.Warning)
        msg.setWindowTitle("Verification Result")
        msg.setText("PASS" if result.success else "FAIL")
        msg.setDetailedText(report)
        msg.exec()

    def _start_worker(self, worker: WorkerThread) -> None:
        self.worker = worker
        self.progress.setValue(0)
        self.operation_value.setText("Running")
        worker.progress.connect(self._progress)
        worker.completed.connect(self._completed)
        worker.failed.connect(self._failed)
        worker.start()

    def _progress(self, done: int, total: int, message: str) -> None:
        self.progress.setValue(int(done * 100 / total))
        self.address_value.setText(f"0x{done:04X} / 0x{total:04X}")
        self.bytes_value.setText(f"{done} / {total} bytes")
        self.window.set_status(message, done, total)

    def _completed(self, result) -> None:
        # GUI thread: apply hardware read/erase bytes to single source of truth.
        if result.data is not None:
            self.window.image.replace(result.data)
        if self._pending_export_path:
            path = self._pending_export_path
            self._pending_export_path = None
            ext = Path(path).suffix.lower()
            if ext == ".hex":
                self.window.file_service.export_hex(path)
            elif ext == ".csv":
                self.window.file_service.export_csv(path)
            else:
                self.window.file_service.export_bin(path)
        self.operation_value.setText(result.message)
        self.window.set_status(result.message, 100, 100)
        QMessageBox.information(self, "Operation Complete", result.message)

    def _failed(self, text: str) -> None:
        self._pending_export_path = None
        self.operation_value.setText("Failed")
        QMessageBox.critical(self, "Operation Failed", text)

    def _build(self) -> None:
        root = QGridLayout(self)
        info = QGroupBox("EEPROM Information")
        info_grid = QGridLayout(info)
        device = self.window.context.active_device
        values = self._device_rows(device)
        for row, (label, value) in enumerate(values):
            info_grid.addWidget(QLabel(label), row, 0)
            info_grid.addWidget(QLabel(value), row, 1)
        ops = QGroupBox("Operation")
        ops_layout = QVBoxLayout(ops)
        self.operation_buttons = []
        for text, slot in [
            ("Read EEPROM", self.start_read),
            ("Write EEPROM", self.start_write),
            ("Erase EEPROM", self.start_erase),
            ("Backup EEPROM", self.start_backup),
            ("Verify EEPROM", self.start_verify),
        ]:
            button = QPushButton(text, clicked=slot)
            self.operation_buttons.append(button)
            ops_layout.addWidget(button)
        progress_box = QGroupBox("Progress")
        progress_grid = QGridLayout(progress_box)
        self.operation_value = QLabel("Idle")
        self.address_value = QLabel("0x0000")
        self.bytes_value = QLabel(f"0 / {self.window.image.size} bytes")
        self.progress = QProgressBar()
        progress_grid.addWidget(QLabel("Current Operation:"), 0, 0)
        progress_grid.addWidget(self.operation_value, 0, 1)
        progress_grid.addWidget(self.progress, 1, 0, 1, 2)
        progress_grid.addWidget(QLabel("Address:"), 2, 0)
        progress_grid.addWidget(self.address_value, 2, 1)
        progress_grid.addWidget(QLabel("Bytes Processed:"), 3, 0)
        progress_grid.addWidget(self.bytes_value, 3, 1)
        root.addWidget(info, 0, 0)
        root.addWidget(ops, 1, 0)
        root.addWidget(progress_box, 0, 1, 2, 1)

    def refresh(self) -> None:
        """Refresh operation counters after device/profile changes."""
        self.bytes_value.setText(f"0 / {self.window.image.size} bytes")

    def hardware_state_changed(self, event) -> None:
        """Enable operations only when hardware is connected."""
        enabled = self.window.hardware_state.connected
        for button in self.operation_buttons:
            button.setEnabled(enabled)
        if not enabled:
            self.operation_value.setText("Disconnected ")

    def _ensure_connected(self) -> bool:
        if self.window.hardware_state.connected:
            return True
        QMessageBox.warning(self, "Hardware Not Connected", "Connect a programmer before running EEPROM operations.")
        return False

    @staticmethod
    def _device_rows(device) -> list[tuple[str, str]]:
        return [
            ("Device:", device.display_name),
            ("Device Address:", ", ".join(f"0x{address:02X}" for address in device.addresses)),
            ("Total Size:", f"{device.size} bytes"),
            ("Page Size:", f"{device.page_size} bytes"),
            ("Write Cycle Time:", f"{device.write_delay_ms} ms"),
        ]

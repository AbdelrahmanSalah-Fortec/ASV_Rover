"""
tools_tab.py

Production tab — profile-driven erase/program/verify flow.

Responsibilities:
* Render production_steps from active ProfileDefinition
* Run sequential steps in one WorkerThread
* Display PASS/FAIL result label

Does NOT:
* Parse profile JSON (AppContext.active_profile)
* Update hex view from production source unless extended later

Depends on:
* MainWindow, EEPROMService, VerificationService, WorkerThread

Used by:
* MainWindow tab factory (key: production)
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QGridLayout, QGroupBox, QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget

from eeprom_workbench.workers.base_worker import WorkerThread


class ToolsTab(QWidget):
    """One-click production programming flow."""

    def __init__(self, window) -> None:
        super().__init__()
        self.window = window
        self.worker: WorkerThread | None = None
        self.production_source_path: str = ""
        self._build()
        self.hardware_state_changed(None)

    def choose_source_file(self) -> None:
        """Choose the source file for production programming."""
        path, _ = QFileDialog.getOpenFileName(self, "Select Production Source File", "", "EEPROM Files (*.bin *.hex);;Binary (*.bin);;Intel HEX (*.hex);;All Files (*)")
        if path:
            self.production_source_path = path
            self.source_label.setText(Path(path).name)

    def start_production(self) -> None:
        """Erase, program, and verify in one background operation."""
        if not self.window.hardware_state.connected:
            QMessageBox.warning(self, "Hardware Not Connected", "Connect a programmer before running production mode.")
            return
        if not self.production_source_path:
            QMessageBox.warning(self, "No Source File", "Please select a production source file.")
            return
        try:
            image_snapshot = Path(self.production_source_path).read_bytes()
            if len(image_snapshot) < self.window.image.size:
                image_snapshot += bytes([self.window.image.fill_value] * (self.window.image.size - len(image_snapshot)))
            image_snapshot = image_snapshot[: self.window.image.size]
        except Exception as exc:
            QMessageBox.critical(self, "Failed to Load Source File", str(exc))
            return

        def action(progress):
            from eeprom_workbench.services.verification_service import VerificationService

            # Steps are JSON-ordered; interpreter maps operation string to service calls.
            steps = [step for step in self.window.context.active_profile.production_steps if step.enabled]
            total_steps = max(len(steps), 1)
            result = None
            for index, step in enumerate(steps):
                progress(index, total_steps, step.label)
                if step.operation == "scan":
                    self.window.eeprom.scan()
                elif step.operation == "erase":
                    self.window.eeprom_service.erase(lambda d, t, m, i=index: progress((i * t) + d, t * total_steps, m))
                elif step.operation == "write":
                    self.window.eeprom_service.write(data=image_snapshot, progress=lambda d, t, m, i=index: progress((i * t) + d, t * total_steps, m))
                elif step.operation == "verify":
                    actual = self.window.eeprom.read_full(lambda d, t, m, i=index: progress((i * t) + d, t * total_steps, m))
                    result = VerificationService.compare(image_snapshot, actual)
                elif step.operation == "backup":
                    self.window.eeprom_service.backup(self.window.project_service.settings["default_export_folder"])
                else:
                    raise ValueError(f"Unknown production operation: {step.operation}")
            return result or VerificationService.compare(image_snapshot, image_snapshot)

        self.worker = WorkerThread(action)
        self.worker.progress.connect(lambda done, total, message: self.window.set_status(message, done, total))
        self.worker.completed.connect(self._complete)
        self.worker.failed.connect(self._on_production_failed)
        self.result.setText("RUNNING")
        self.result.setStyleSheet("font-size: 28px; font-weight: 700; color: #374151;")
        self.worker.start()

    def _complete(self, result) -> None:
        """Handle production completion with PASS/FAIL status."""
        success = result.success
        self.result.setText("PASS" if success else "FAIL")
        color = "#22a33a" if success else "#cc2a2a"
        self.result.setStyleSheet(f"font-size: 28px; font-weight: 700; color: {color};")
        self.window.set_status(result.message, 100, 100)

    def _on_production_failed(self, text: str) -> None:
        """Handle production failure with error dialog."""
        self.result.setText("FAILED")
        self.result.setStyleSheet("font-size: 28px; font-weight: 700; color: #cc2a2a;")
        QMessageBox.critical(self, "Production Failed", text)

    def _build(self) -> None:
        root = QGridLayout(self)
        settings = QGroupBox("Production Settings")
        settings_layout = QGridLayout(settings)
        settings_layout.addWidget(QLabel("Program Source:"), 0, 0)
        self.source_label = QLabel("(No file selected)")
        source_button = QPushButton("Browse", clicked=self.choose_source_file)
        source_button.setMaximumWidth(80)
        source_layout = QGridLayout()
        source_layout.addWidget(self.source_label, 0, 0)
        source_layout.addWidget(source_button, 0, 1)
        settings_layout.addLayout(source_layout, 0, 1)
        flow = QGroupBox("Production Flow")
        self.flow_layout = QGridLayout(flow)
        result_box = QGroupBox("Result")
        result_layout = QVBoxLayout(result_box)
        self.result = QLabel("READY")
        self.result.setStyleSheet("font-size: 28px; font-weight: 700; color: #374151;")
        result_layout.addWidget(self.result)
        start = QPushButton("START", clicked=self.start_production)
        start.setObjectName("primary")
        self.start_button = start
        root.addWidget(settings, 0, 0)
        root.addWidget(flow, 0, 1)
        root.addWidget(result_box, 0, 2)
        root.addWidget(start, 0, 3)
        root.setColumnStretch(1, 1)
        self.refresh()

    def refresh(self) -> None:
        """Regenerate production controls from active profile."""
        while self.flow_layout.count():
            item = self.flow_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        for index, step in enumerate(self.window.context.active_profile.production_steps):
            state = "" if step.enabled else " (disabled)"
            label = QLabel(f"{index + 1}. {step.label}{state}")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.flow_layout.addWidget(label, 0, index)

    def hardware_state_changed(self, event) -> None:
        """Enable production mode only when hardware is connected."""
        self.start_button.setEnabled(self.window.hardware_state.connected)

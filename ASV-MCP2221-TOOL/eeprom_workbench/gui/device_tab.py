"""
device_tab.py

Device tab — programmer connection and I2C bus scan.

Responsibilities:
* Connect/disconnect MCP2221 via driver (GUI thread)
* Start ScanWorker; apply results to HardwareState and scan table
* Show connection errors via QMessageBox on GUI thread

Does NOT:
* Read/write full EEPROM (see ProgrammerTab)
* Own duplicate scan state (uses HardwareState)

Depends on:
* MainWindow, ScanWorker, hardware.errors

Used by:
* MainWindow tab factory (key: device)
"""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from eeprom_workbench.workers.scan_worker import ScanWorker
from eeprom_workbench.hardware.errors import HardwareConnectionError


class DeviceTab(QWidget):
    """
    Manage programmer connection and I2C scanning.

    scan_worker runs off-thread; _scan_complete updates widgets on main thread.
    """

    def __init__(self, window) -> None:
        super().__init__()
        self.window = window
        self.scan_worker: ScanWorker | None = None
        self._build()
        self.hardware_state_changed(None)

    def connect_device(self) -> None:
        """Connect to the active programmer."""
        try:
            info = self.window.driver.connect()
        except (HardwareConnectionError, Exception) as exc:
            self.window.hardware_state.set_disconnected()
            self._clear_scan_table()
            self.status_value.setText("DISCONNECTED")
            self._show_connection_error(str(exc))
            self._log(f"Connection failed: {exc}")
            return
        self.device_value.setText(info.device)
        self.firmware_value.setText(info.firmware)
        self.serial_value.setText(info.serial_number)
        self.window.hardware_state.set_connected(active_eeprom="No devices detected")
        self._log(f"{info.device} Connected")

    def disconnect_device(self) -> None:
        """Disconnect from the active programmer."""
        self.window.driver.disconnect()
        self.window.hardware_state.set_disconnected()
        self._clear_scan_table()
        self._log("Programmer Disconnected")

    def scan_bus(self) -> None:
        """Scan I2C bus in a worker thread."""
        # Clear before scan so UI does not show stale devices during refresh.
        self.window.hardware_state.clear_scan_results()
        self._clear_scan_table()
        if not self.window.hardware_state.connected:
            self._log("No devices detected")
            return
        self.scan_worker = ScanWorker(self.window.scanner)
        self.scan_worker.completed.connect(self._scan_complete)
        self.scan_worker.failed.connect(self._scan_failed)
        self.scan_worker.start()
        self._log("Scanning I2C bus...")

    def _scan_complete(self, devices: list[tuple[int, str]]) -> None:
        self.window.hardware_state.set_scan_results(devices)
        self.scan_table.setRowCount(len(devices))
        for row, (address, kind) in enumerate(devices):
            self.scan_table.setItem(row, 0, QTableWidgetItem(f"0x{address:02X}"))
            self.scan_table.setItem(row, 1, QTableWidgetItem(kind))
        self._log(f"Scan completed. {len(devices)} device(s) found." if devices else "No devices detected")

    def _scan_failed(self, text: str) -> None:
        self.window.hardware_state.clear_scan_results()
        self._clear_scan_table()
        self._log(f"Scan failed: {text}")

    def _build(self) -> None:
        root = QHBoxLayout(self)
        left = QVBoxLayout()
        info = QGroupBox("Programmer Information")
        grid = QGridLayout(info)
        self.status_value = QLabel("DISCONNECTED")
        self.device_value = QLabel(self.window.driver.get_device_info().device)
        self.vid_value = QLabel("Provided by driver")
        self.firmware_value = QLabel("Unknown")
        self.serial_value = QLabel("Unknown")
        self.speed = QComboBox()
        self.speed.addItems(["100 kHz", "400 kHz"])
        rows = [
            ("Status:", self.status_value),
            ("Device:", self.device_value),
            ("VID / PID:", self.vid_value),
            ("Firmware:", self.firmware_value),
            ("Serial Number:", self.serial_value),
            ("I2C Speed:", self.speed),
        ]
        for row, (label, widget) in enumerate(rows):
            grid.addWidget(QLabel(label), row, 0)
            grid.addWidget(widget, row, 1)
        buttons = QHBoxLayout()
        self.connect_button = QPushButton("Connect", clicked=self.connect_device)
        self.disconnect_button = QPushButton("Disconnect", clicked=self.disconnect_device)
        self.refresh_button = QPushButton("Refresh", clicked=self.connect_device)
        buttons.addWidget(self.connect_button)
        buttons.addWidget(self.disconnect_button)
        buttons.addWidget(self.refresh_button)
        left.addWidget(info)
        left.addLayout(buttons)
        log_box = QGroupBox("Log")
        log_layout = QVBoxLayout(log_box)
        self.log = QTextEdit(readOnly=True)
        log_layout.addWidget(self.log)
        left.addWidget(log_box)

        scan = QGroupBox("I2C Bus Scan")
        scan_layout = QVBoxLayout(scan)
        self.scan_button = QPushButton("Scan Bus", clicked=self.scan_bus)
        self.scan_table = QTableWidget(0, 2)
        self.scan_table.setHorizontalHeaderLabels(["Address (7-bit)", "Device"])
        self.scan_table.horizontalHeader().setStretchLastSection(True)
        scan_layout.addWidget(self.scan_button, alignment=Qt.AlignmentFlag.AlignLeft)
        scan_layout.addWidget(self.scan_table)
        root.addLayout(left, 1)
        root.addWidget(scan, 1)

    def refresh(self) -> None:
        """Refresh displayed programmer and device configuration."""
        self.device_value.setText(self.window.driver.get_device_info().device)

    def hardware_state_changed(self, event) -> None:
        """Reflect centralized hardware state changes."""
        connected = self.window.hardware_state.connected
        self.status_value.setText("CONNECTED" if connected else "DISCONNECTED")
        self.disconnect_button.setEnabled(connected)
        self.scan_button.setEnabled(connected)
        if not connected:
            self._clear_scan_table()
            self.firmware_value.setText("Unknown")
            self.serial_value.setText("Unknown")

    def _clear_scan_table(self) -> None:
        self.scan_table.setRowCount(0)

    def _show_connection_error(self, details: str) -> None:
        message = QMessageBox(self)
        message.setIcon(QMessageBox.Icon.Critical)
        message.setWindowTitle("MCP2221 Connection Failed")
        message.setText("Unable to initialize MCP2221.")
        message.setDetailedText(f"Details: {details}")
        message.exec()

    def _log(self, message: str) -> None:
        self.log.append(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")

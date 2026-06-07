"""
hex_editor_tab.py

Hex editor tab — fixed-size grid bound to EEPROMImage.

Responsibilities:
* Display 16 bytes per row from window.image
* Edit bytes via image.set_byte (undo/redo stacks local edit history only)
* Search and go-to-address navigation

Does NOT:
* Store a shadow copy of EEPROM data (always reads image)
* Write hardware directly

Depends on:
* MainWindow.image observer refresh

Used by:
* MainWindow tab factory (key: hex_editor)
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class HexEditorTab(QWidget):
    """
    Professional fixed-size EEPROM hex editor.

    _updating guards re-entrancy when programmatically refreshing cells.
    """

    def __init__(self, window) -> None:
        super().__init__()
        self.window = window
        self.undo_stack: list[tuple[int, int, int]] = []
        self.redo_stack: list[tuple[int, int, int]] = []
        self._updating = False
        self._build()
        self.refresh()

    def refresh(self) -> None:
        """Reload table from the EEPROM image."""
        self._updating = True
        self.table.setRowCount(64)
        for row in range(64):
            address = row * 16
            self.table.setItem(row, 0, QTableWidgetItem(f"{address:04X}"))
            ascii_chars = []
            for col in range(16):
                value = self.window.image.get_byte(address + col)
                item = QTableWidgetItem(f"{value:02X}")
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, col + 1, item)
                ascii_chars.append(chr(value) if 32 <= value <= 126 else ".")
            ascii_item = QTableWidgetItem("".join(ascii_chars))
            ascii_item.setFlags(ascii_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row, 17, ascii_item)
        self._updating = False
        self.size_label.setText(f"Size: {self.window.image.size} bytes")

    def undo(self) -> None:
        """Undo the last byte edit."""
        if self.undo_stack:
            address, old, new = self.undo_stack.pop()
            self.redo_stack.append((address, new, old))
            self._set_byte(address, old, track=False)

    def redo(self) -> None:
        """Redo the last byte edit."""
        if self.redo_stack:
            address, old, new = self.redo_stack.pop()
            self.undo_stack.append((address, old, new))
            self._set_byte(address, new, track=False)

    def go_to_address(self) -> None:
        """Scroll to an address."""
        text, ok = QInputDialog.getText(self, "Go To Address", "Address:", text="0x0000")
        if ok:
            address = int(text.strip(), 16 if text.lower().startswith("0x") else 10)
            self.table.scrollToItem(self.table.item(address // 16, 0), QAbstractItemView.ScrollHint.PositionAtCenter)
            self.table.setCurrentCell(address // 16, address % 16 + 1)

    def search(self) -> None:
        """Search for a hex byte or ASCII string."""
        query = self.search_box.text().strip()
        if not query:
            return
        haystack = bytes(self.window.image.data)
        needle = bytes.fromhex(query) if all(ch in "0123456789abcdefABCDEF " for ch in query) else query.encode()
        index = haystack.find(needle)
        if index >= 0:
            self.table.setCurrentCell(index // 16, index % 16 + 1)
            self.table.scrollToItem(self.table.item(index // 16, index % 16 + 1), QAbstractItemView.ScrollHint.PositionAtCenter)
        else:
            QMessageBox.information(self, "Find", "No match found.")

    def _cell_changed(self, row: int, column: int) -> None:
        if self._updating or not 1 <= column <= 16:
            return
        # All byte mutations go through EEPROMImage so observers stay consistent.
        item = self.table.item(row, column)
        address = row * 16 + column - 1
        try:
            new_value = int(item.text().strip(), 16)
            old_value = self.window.image.get_byte(address)
            self.window.image.set_byte(address, new_value)
            self.undo_stack.append((address, old_value, new_value))
            self.redo_stack.clear()
            item.setBackground(QColor("#fff1a8"))
            self._refresh_ascii(row)
        except Exception as exc:
            QMessageBox.warning(self, "Invalid Byte", str(exc))
            item.setText(f"{self.window.image.get_byte(address):02X}")

    def _set_byte(self, address: int, value: int, track: bool) -> None:
        old = self.window.image.get_byte(address)
        self.window.image.set_byte(address, value)
        if track:
            self.undo_stack.append((address, old, value))
        row, column = address // 16, address % 16 + 1
        self._updating = True
        self.table.item(row, column).setText(f"{value:02X}")
        self._updating = False
        self._refresh_ascii(row)

    def _refresh_ascii(self, row: int) -> None:
        chars = []
        for col in range(16):
            value = self.window.image.get_byte(row * 16 + col)
            chars.append(chr(value) if 32 <= value <= 126 else ".")
        self.table.item(row, 17).setText("".join(chars))

    def _build(self) -> None:
        root = QVBoxLayout(self)
        toolbar = QHBoxLayout()
        toolbar.addWidget(QPushButton("Open", clicked=self.window.programmer_tab.start_read))
        toolbar.addWidget(QPushButton("Save", clicked=self.window.programmer_tab.start_write))
        toolbar.addWidget(QPushButton("Undo", clicked=self.undo))
        toolbar.addWidget(QPushButton("Redo", clicked=self.redo))
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Find")
        toolbar.addWidget(self.search_box)
        toolbar.addWidget(QPushButton("Find", clicked=self.search))
        toolbar.addWidget(QPushButton("Go To", clicked=self.go_to_address))
        toolbar.addStretch(1)
        self.size_label = QLabel()
        toolbar.addWidget(self.size_label)
        self.table = QTableWidget(0, 18)
        self.table.setHorizontalHeaderLabels(["Address", *[f"{i:02X}" for i in range(16)], "ASCII"])
        self.table.cellChanged.connect(self._cell_changed)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        root.addLayout(toolbar)
        root.addWidget(self.table)

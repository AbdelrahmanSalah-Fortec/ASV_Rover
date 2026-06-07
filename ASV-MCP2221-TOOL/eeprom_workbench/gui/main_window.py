"""
main_window.py

Primary application window and composition root.

Responsibilities:
* Wire services, driver, device plugin, EEPROMImage, AppContext
* Build tabs from APP_TABS, menus, status bar, theme
* Route HardwareState and EEPROMImage observer events to tabs
* Hot reload JSON, switch profile/programmer

Does NOT:
* Perform I2C inside event handlers for long operations (tabs use workers)

Depends on:
* config, services, models, gui tabs, drivers/devices registries

Used by:
* eeprom_workbench.main
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMainWindow, QProgressBar, QStatusBar, QTabWidget
from PySide6.QtGui import QIcon
from pathlib import Path

from eeprom_workbench.config.app_context import AppContext
from eeprom_workbench.config.loader import DefinitionLoader
from eeprom_workbench.config.tabs import APP_TABS
from eeprom_workbench.devices.registry import EEPROMDeviceRegistry
from eeprom_workbench.drivers.registry import ProgrammerRegistry
from eeprom_workbench.gui.device_tab import DeviceTab
from eeprom_workbench.gui.hex_editor_tab import HexEditorTab
from eeprom_workbench.gui.programmer_tab import ProgrammerTab
from eeprom_workbench.gui.settings_tab import SettingsTab
from eeprom_workbench.gui.tools_tab import ToolsTab
from eeprom_workbench.hardware.i2c_scanner import I2CScanner
from eeprom_workbench.models.eeprom_image import EEPROMImage
from eeprom_workbench.models.events import ModelEvent
from eeprom_workbench.services.eeprom_service import EEPROMService
from eeprom_workbench.services.file_service import FileService
from eeprom_workbench.services.hardware_state import HardwareState
from eeprom_workbench.services.project_service import ProjectService


class MainWindow(QMainWindow):
    """
    Primary EEPROM Workbench window.

    Owns the single EEPROMImage instance and HardwareState; tabs access
    them via self.window and must not duplicate byte buffers.
    """

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("ASV EEPROM Workbench v1.0 - by FORTEC-EGYPT")
        icon_path = (
            Path(__file__).resolve().parent.parent
            / "assets"
            / "icons"
            / "app_icon.ico"
        )
        self.setWindowIcon(QIcon(str(icon_path)))
        print(icon_path)
        print(icon_path.exists())
        self.resize(1180, 760)

        self.project_service = ProjectService()
        self.definition_loader = DefinitionLoader()
        devices = self.definition_loader.load_devices()
        profiles = self.definition_loader.load_profiles()
        if not devices or not profiles:
            raise RuntimeError("At least one device definition and one profile JSON file are required")
        profile_key = self.project_service.settings.get("active_profile") or next(iter(profiles))
        active_profile = profiles.get(profile_key, next(iter(profiles.values())))
        active_device = devices[active_profile.device_key]
        self.context = AppContext(devices=devices, profiles=profiles, active_device=active_device, active_profile=active_profile)
        self.hardware_state = HardwareState()
        self.hardware_state.subscribe(self._hardware_state_changed)
        self.driver = ProgrammerRegistry.create(self.project_service.settings["programmer_plugin"])
        self.eeprom = EEPROMDeviceRegistry.create(self.driver, self.context.active_device)
        self.image = EEPROMImage(size=self.context.active_device.size, fill_value=self.context.active_device.erase_value)
        self.image.subscribe(self._image_changed)
        self.eeprom_service = EEPROMService(self.eeprom, self.image)
        self.file_service = FileService(self.image)
        self.scanner = I2CScanner(self.driver, self.context.devices)

        self._build_menu()
        self._build_tabs()
        self._build_status_bar()
        self._apply_theme()

    def set_status(self, text: str, done: int | None = None, total: int | None = None) -> None:
        """Update status-bar operation text and optional progress."""
        self.operation_label.setText(text)
        if done is not None and total:
            self.progress.setValue(int(done * 100 / total))

    def refresh_connection_status(self) -> None:
        """Refresh the status bar connection label."""
        if not hasattr(self, "connection_label"):
            return
        name = self.driver.get_device_info().device
        self.connection_label.setText(f"{name} Connected \u2705" if self.hardware_state.connected else f"{name} Disconnected \u274C")

    def refresh_image_views(self) -> None:
        """Refresh all tabs displaying image data."""
        for tab in self.generated_tabs.values():
            refresh = getattr(tab, "refresh", None)
            if callable(refresh):
                refresh()

    def reload_configuration(self) -> None:
        """Hot-load device definitions and profiles from disk."""
        devices = self.definition_loader.load_devices()
        profiles = self.definition_loader.load_profiles()
        self.context.reload(devices, profiles)
        self.scanner.devices = devices
        self._rebuild_eeprom_for_active_device()
        self.refresh_image_views()
        self.detected_label.setText(f"EEPROM: {self.context.active_device.display_name}")
        self.set_status("Configuration reloaded", 100, 100)

    def select_profile(self, profile_key: str) -> None:
        """Switch active profile and resize/reconfigure the image when needed."""
        previous_size = self.context.active_device.size
        self.context.set_profile(profile_key)
        self.project_service.settings["active_profile"] = profile_key
        self.project_service.save()
        self._rebuild_eeprom_for_active_device()
        if self.context.active_device.size != previous_size:
            self.image.resize(self.context.active_device.size, self.context.active_device.erase_value)
        self.detected_label.setText(f"EEPROM: {self.context.active_device.display_name}")
        self.refresh_image_views()

    def select_programmer(self, plugin_key: str) -> None:
        """Switch active programmer plugin at runtime."""
        if self.driver.is_connected():
            self.driver.disconnect()
        self.driver = ProgrammerRegistry.create(plugin_key)
        self._rebuild_eeprom_for_active_device()
        self.scanner = I2CScanner(self.driver, self.context.devices)
        self.project_service.settings["programmer_plugin"] = plugin_key
        self.project_service.save()
        self.hardware_state.set_disconnected()
        self.refresh_connection_status()
        self.refresh_image_views()

    def _rebuild_eeprom_for_active_device(self) -> None:
        self.eeprom = EEPROMDeviceRegistry.create(self.driver, self.context.active_device)
        self.eeprom_service.eeprom = self.eeprom

    def _image_changed(self, event: ModelEvent) -> None:
        # Central refresh keeps hex editor and any image-bound tab in sync.
        if event.name in {"image_replaced", "image_resized", "byte_changed", "image_saved"}:
            self.refresh_image_views()

    def _hardware_state_changed(self, event: ModelEvent) -> None:
        self.refresh_connection_status()
        if hasattr(self, "disconnect_action"):
            self.disconnect_action.setEnabled(self.hardware_state.connected)
        for tab in getattr(self, "generated_tabs", {}).values():
            handler = getattr(tab, "hardware_state_changed", None)
            if callable(handler):
                handler(event)

    def _build_menu(self) -> None:
        menu = self.menuBar()
        file_menu = menu.addMenu("&File")
        file_menu.addAction("Exit", self.close)
        device_menu = menu.addMenu("&Device")
        self.connect_action = device_menu.addAction("Connect", lambda: self.device_tab.connect_device())
        self.disconnect_action = device_menu.addAction("Disconnect", lambda: self.device_tab.disconnect_device())
        self.disconnect_action.setEnabled(False)
        tools_menu = menu.addMenu("&Tools")
        self.reload_configuration_action = tools_menu.addAction("Reload Configuration", self.reload_configuration)


    def _build_tabs(self) -> None:
        tabs = QTabWidget()
        factories = {
            "device": DeviceTab,
            "programmer": ProgrammerTab,
            "hex_editor": HexEditorTab,
            "production": ToolsTab,
            "settings": SettingsTab,
        }
        self.generated_tabs = {}
        for tab_definition in APP_TABS:
            tab = factories[tab_definition.key](self)
            self.generated_tabs[tab_definition.key] = tab
            setattr(self, f"{tab_definition.key}_tab", tab)
            tabs.addTab(tab, tab_definition.title)
        self.tools_tab = self.production_tab
        self.setCentralWidget(tabs)

    def _build_status_bar(self) -> None:
        status = QStatusBar()
        self.connection_label = status_label(f"{self.driver.get_device_info().device} Disconnected \u274C")
        self.detected_label = status_label("EEPROM: No devices detected")
        self.operation_label = status_label("Idle")
        self.progress = QProgressBar()
        self.progress.setMaximumWidth(180)
        self.progress.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status.addWidget(self.connection_label)
        status.addPermanentWidget(self.detected_label)
        status.addPermanentWidget(self.operation_label)
        status.addPermanentWidget(self.progress)
        self.setStatusBar(status)

    def _apply_theme(self) -> None:
        """Apply the UI theme from project settings (Light or Dark)."""
        theme = str(self.project_service.settings.get("theme", "Light")).lower()
        if theme == "dark":
            self.setStyleSheet(
                """ 
                    QMainWindow, QWidget { background: #1e1e1e;   color: #e5e7eb;font-size: 12px;}
                    QMenuBar {  background: #252526; color: #e5e7eb; }
                    QMenuBar::item { background: transparent; padding: 4px 8px; }
                    QMenuBar::item:selected {   background: #2d2d30;}
                    QMenu { background: #252526; color: #e5e7eb; border: 1px solid #3c3c3c; }
                    QMenu::item:selected { background: #094771; }
                    QTabWidget::pane {border: 1px solid #3c3c3c; }
                    QTabBar::tab { background: #252526; color: #c9d1d9; padding: 7px 13px; border-bottom: 2px solid transparent; }
                    QTabBar::tab:selected { background: #1e1e1e; border-color: #3794ff; color: #ffffff; }
                    QTabBar::tab:hover {background: #2d2d30;}
                    QGroupBox {border: 1px solid #3c3c3c;border-radius: 6px;margin-top: 12px;padding: 12px;background: #252526;}
                    QGroupBox::title {subcontrol-origin: margin;left: 10px;padding: 0 4px;font-weight: 600;color: #ffffff;}
                    QPushButton { background: #2d2d30;color: #e5e7eb;border: 1px solid #555555;border-radius: 4px; padding: 7px 12px;}
                    QPushButton:hover {border-color: #3794ff;background: #333337;}
                    QPushButton:pressed {background: #094771;}
                    QPushButton#primary {background: #0e639c;color: #ffffff;border: 1px solid #3794ff;}
                    QPushButton#primary:hover {background: #1177bb;}
                    QTableWidget,
                    QTextEdit,
                    QPlainTextEdit,
                    QLineEdit,
                    QComboBox,
                    QListWidget {background: #1e1e1e;color: #e5e7eb;border: 1px solid #3c3c3c;selection-background-color: #094771;selection-color: #ffffff;}
                    QHeaderView::section {background: #2d2d30;color: #e5e7eb;padding: 6px;border: 0;border-right: 1px solid #3c3c3c;}
                    QStatusBar {background: #252526;color: #e5e7eb;border-top: 1px solid #3c3c3c;}
                    QScrollBar:vertical {background: #252526;width: 12px;margin: 0;}
                    QScrollBar::handle:vertical {background: #555555;min-height: 20px;border-radius: 4px;}
                    QScrollBar::handle:vertical:hover {background: #777777;}
                    QScrollBar:horizontal {background: #252526;height: 12px;}
                    QScrollBar::handle:horizontal {background: #555555;min-width: 20px;border-radius: 4px;}
                    QProgressBar {border: 1px solid #3c3c3c;border-radius: 4px;text-align: center;background: #1e1e1e;}
                    QProgressBar::chunk {background-color: #0e639c;}
                    """
                        )
        else:
            # Light theme (default)
            self.setStyleSheet(
                """
                QMainWindow, QWidget { background: #f6f8fb; color: #111827; font-size: 12px; }
                QMenuBar, QTabBar::tab { background: #ffffff; }
                QTabBar::tab { padding: 7px 13px; border-bottom: 2px solid transparent; }
                QTabBar::tab:selected { border-color: #1d6adf; color: #0f4fb3; }
                QGroupBox { border: 1px solid #d8dee8; border-radius: 6px; margin-top: 12px; padding: 12px; background: #ffffff; }
                QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; font-weight: 600; }
                QPushButton { background: #ffffff; border: 1px solid #cbd5e1; border-radius: 4px; padding: 7px 12px; }
                QPushButton:hover { border-color: #1d6adf; }
                QPushButton:pressed { background: #eaf2ff; }
                QPushButton#primary { background: #1d6adf; color: #ffffff; border-color: #1d6adf; }
                QTableWidget, QTextEdit, QLineEdit, QComboBox, QListWidget { background: #ffffff; border: 1px solid #d8dee8; }
                QHeaderView::section { background: #f1f5f9; padding: 6px; border: 0; border-right: 1px solid #d8dee8; }
                """
            )


def status_label(text: str):
    """Create a compact status label."""
    from PySide6.QtWidgets import QLabel

    label = QLabel(text)
    label.setMinimumWidth(150)
    return label

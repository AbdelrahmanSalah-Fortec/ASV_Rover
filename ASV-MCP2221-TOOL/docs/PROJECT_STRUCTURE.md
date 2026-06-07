# Project Structure

Complete layout of the EEPROM Workbench repository (application package and runtime assets). Paths are relative to the repository root unless noted.

## Repository Tree

```text
ASV-MCP2221-TOOL/
│
├── main.py                          # Entry: imports eeprom_workbench.main
├── requirements.txt                 # Python dependencies
├── eeprom_workbench.spec            # PyInstaller build specification
├── settings.json                    # Runtime user settings (created/updated by app)
├── README.md                        # Quick start and feature summary
│
├── device_definitions/              # Hot-loadable EEPROM geometry (JSON)
│   ├── at24c02.json
│   ├── at24c04.json
│   ├── at24c08.json
│   ├── at24c16.json
│   ├── at24c32.json
│   ├── at24c64.json
│   └── at24c256.json
│
│
├── logs/                            # Rotating log files (runtime)
│   └── eeprom_workbench.log
│
├── docs/                            # Architecture and developer documentation
│   ├── ARCHITECTURE.md
│   ├── LAYERS.md
│   ├── DATA_FLOW.md
│   ├── THREADING.md
│   ├── ARCHITECTURE_RULES.md
│   ├── DEVELOPER_GUIDE.md
│   ├── PROJECT_STRUCTURE.md
│   ├── FUTURE_EXPANSION.md
│   └── architecture.md              # Legacy short overview (see ARCHITECTURE.md)
│
└── eeprom_workbench/                # Main Python package
    │
    ├── __init__.py                  # Package version
    ├── main.py                      # QApplication bootstrap
    │
    ├── assets/
    │   └── icons/
    │       └── app.svg
    │
    ├── config/                      # JSON loaders and runtime context
    │   ├── __init__.py
    │   ├── app_context.py
    │   ├── definitions.py
    │   ├── loader.py
    │   └── tabs.py
    │
    ├── gui/                         # PySide6 views (main thread)
    │   ├── main_window.py
    │   ├── device_tab.py
    │   ├── programmer_tab.py
    │   ├── hex_editor_tab.py
    │   ├── tools_tab.py
    │   └── settings_tab.py
    │
    ├── workers/                     # QThread background operations
    │   ├── base_worker.py
    │   ├── read_worker.py
    │   ├── write_worker.py
    │   └── scan_worker.py
    │
    ├── services/                    # Application use cases
    │   ├── eeprom_service.py
    │   ├── file_service.py
    │   ├── verification_service.py
    │   ├── project_service.py
    │   └── hardware_state.py
    │
    ├── models/                      # State and observer primitives
    │   ├── eeprom_image.py
    │   ├── device_info.py
    │   ├── events.py
    │   └── operation_result.py
    │
    ├── devices/                     # EEPROM device plugins
    │   ├── __init__.py
    │   ├── base.py
    │   ├── generic_i2c_eeprom.py
    │   └── registry.py
    │
    ├── drivers/                     # Programmer plugins
    │   ├── __init__.py
    │   ├── base.py
    │   ├── registry.py
    │   └── mcp2221/
    │       ├── __init__.py
    │       └── driver.py
    │
    ├── hardware/                    # Shared hardware contracts and scanner
    │   ├── eeprom_base.py
    │   ├── errors.py
    │   └── i2c_scanner.py
    │
    └── utils/                       # Pure helpers
        ├── crc.py
        ├── hex_utils.py
        └── logger.py
```

## Folder Reference

### `eeprom_workbench/gui/`

| | |
|---|---|
| **Purpose** | PySide6 UI: main window, tabs, dialogs, themes |
| **Depends on** | `services`, `workers`, `models`, `config`, `drivers.registry`, `hardware.errors` |
| **Allowed imports** | Layers above; Qt widgets |
| **Forbidden imports** | `busio`, `board`, direct `MCP2221Driver` I2C calls |

### `eeprom_workbench/workers/`

| | |
|---|---|
| **Purpose** | `QThread` wrappers; emit progress/completion signals |
| **Depends on** | `services`, `hardware.i2c_scanner`, `PySide6.QtCore` |
| **Allowed imports** | Services, hardware scanner, worker base |
| **Forbidden imports** | `gui`, Qt widgets |

### `eeprom_workbench/services/`

| | |
|---|---|
| **Purpose** | Business logic: EEPROM ops, files, verify, settings, hardware state |
| **Depends on** | `models`, `devices` (injected), `utils`, `hardware.eeprom_base` |
| **Allowed imports** | Models, utils, hardware types |
| **Forbidden imports** | `gui`, `PySide6`, Blinka |

### `eeprom_workbench/models/`

| | |
|---|---|
| **Purpose** | `EEPROMImage`, results, observer events |
| **Depends on** | `utils` (CRC, hex) for image only |
| **Allowed imports** | `utils`, stdlib |
| **Forbidden imports** | `gui`, `drivers`, `devices`, Qt |

### `eeprom_workbench/devices/`

| | |
|---|---|
| **Purpose** | EEPROM algorithms parameterized by JSON |
| **Depends on** | `drivers.base`, `config.definitions` |
| **Allowed imports** | Drivers, config, hardware progress type |
| **Forbidden imports** | `gui`, Qt |

### `eeprom_workbench/drivers/`

| | |
|---|---|
| **Purpose** | USB/programmer I2C access |
| **Depends on** | Blinka (lazy), `config`, `models.device_info` |
| **Allowed imports** | Hardware errors, definitions |
| **Forbidden imports** | `gui`, `services`, Qt |

### `eeprom_workbench/hardware/`

| | |
|---|---|
| **Purpose** | Errors, scanner, legacy `EEPROMBase` contract |
| **Depends on** | `drivers.base`, `config.definitions` |
| **Allowed imports** | Drivers (interface), config |
| **Forbidden imports** | `gui`, Qt |

### `eeprom_workbench/config/`

| | |
|---|---|
| **Purpose** | Load JSON; hold `AppContext` and tab metadata |
| **Depends on** | stdlib, `definitions` |
| **Allowed imports** | Internal config modules |
| **Forbidden imports** | Hardware, GUI |

### `eeprom_workbench/utils/`

| | |
|---|---|
| **Purpose** | CRC, Intel HEX, logging |
| **Depends on** | stdlib only |
| **Allowed imports** | stdlib |
| **Forbidden imports** | All application layers |

### `device_definitions/` (repo root)

| | |
|---|---|
| **Purpose** | Per-part EEPROM geometry and plugin key |
| **Consumed by** | `DefinitionLoader` |
| **Format** | JSON; see `DEVELOPER_GUIDE.md` |

### `profiles/` (repo root)

| | |
|---|---|
| **Purpose** | Named layouts and production flows |
| **Consumed by** | `DefinitionLoader`, `ToolsTab` |

## Package Entry Points

| File | Role |
|------|------|
| `main.py` | Script entry for development and PyInstaller |
| `eeprom_workbench/main.py` | `main()` — logging + `QApplication` |
| `eeprom_workbench/gui/main_window.py` | Application composition root |

## Build Artifacts (not in source control)

```text
dist/          # PyInstaller output
build/         # PyInstaller work files
.venv/         # Local virtual environment
```

## Related Documentation

- [LAYERS.md](LAYERS.md)
- [DEVELOPER_GUIDE.md](DEVELOPER_GUIDE.md)

# EEPROM Workbench

Production-oriented PySide6 desktop application for reading, writing, verifying, editing, and managing JSON-defined I2C EEPROM devices through plugin-based programmers.

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

The application connects only to live hardware. If hardware initialization fails, the application stays disconnected and shows a connection error. MCP2221 support follows Adafruit's desktop Blinka flow, which uses `adafruit-blinka` with the `BLINKA_MCP2221=1` environment flag.

## Features

- MCP2221 programmer connection management and I2C scanning
- EEPROM device definitions loaded dynamically from `device_definitions/`
- Structured layouts and production flows loaded dynamically from `profiles/`
- Threaded read, write, erase, backup, scan, and verify operations
- Hex editor with modified-byte highlighting, undo/redo, search, copy/paste, and go-to-address
- BIN, Intel HEX, and CSV import/export
- CRC32 verification and report generation
- JSON settings, rotating logs, and recent-file tracking

## Build

```powershell
pyinstaller eeprom_workbench.spec
```

## Documentation

| Guide | Description |
|-------|-------------|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System architecture, diagrams, flows |
| [docs/LAYERS.md](docs/LAYERS.md) | Layer responsibilities and forbidden imports |
| [docs/DATA_FLOW.md](docs/DATA_FLOW.md) | EEPROMImage ownership rules |
| [docs/THREADING.md](docs/THREADING.md) | Qt worker thread model |
| [docs/ARCHITECTURE_RULES.md](docs/ARCHITECTURE_RULES.md) | Mandatory architecture rules |
| [docs/DEVELOPER_GUIDE.md](docs/DEVELOPER_GUIDE.md) | Setup and extension how-tos |
| [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md) | Full repository tree |
| [docs/FUTURE_EXPANSION.md](docs/FUTURE_EXPANSION.md) | Roadmap extension points |

Legacy short index: [docs/architecture.md](docs/architecture.md).

## Hot Loading

Add or edit JSON files in `device_definitions/` and `profiles/`, then use **Reload Configuration** from the app menu or the Structured View tab. No Python changes are required for new compatible profiles.

# Developer Guide

This guide helps new contributors set up EEPROM Workbench, understand the repository layout, and extend devices, programmers, profiles, and UI tabs without breaking architecture rules.

## Prerequisites

- Windows 10/11 (primary target; Linux may work with udev rules for MCP2221)
- Python 3.10+
- MCP2221 USB programmer with Adafruit Blinka support
- MCP2221 drivers installed per Adafruit documentation

## Project Structure

See [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) for the full tree and import rules.

High-level layout:

```text
ASV-MCP2221-TOOL/
├── main.py                 # Launcher
├── settings.json           # User preferences (runtime)
├── device_definitions/     # EEPROM JSON (hot-loadable)
├── profiles/               # Profile JSON (hot-loadable)
├── logs/                   # Rotating application logs
├── docs/                   # Architecture documentation
├── eeprom_workbench/       # Python package
└── eeprom_workbench.spec   # PyInstaller spec
```

## First-Time Setup

```powershell
cd ASV-MCP2221-TOOL
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Ensure `device_definitions/` and `profiles/` each contain at least one `*.json` file before starting.

## Running the Application

From the repository root (so JSON paths resolve):

```powershell
python main.py
```

Environment: MCP2221 driver sets `BLINKA_MCP2221=1` on connect inside `MCP2221Driver`.

## How to Add a New EEPROM (JSON only)

When the device follows standard I2C EEPROM paging (AT24C family):

1. Copy an existing file in `device_definitions/` (e.g. `at24c08.json`).
2. Adjust `key`, `display_name`, `size`, `page_size`, `block_size`, `addresses`, `write_delay_ms`, `erase_value`.
3. Keep `"plugin": "generic_i2c_eeprom"` unless you need custom behavior.
4. Create or update a profile in `profiles/` with matching `device_key`.
5. In the app: **Tools → Reload Configuration**.

Example address list for multi-block parts must match hardware (AT24C08 uses two 7-bit addresses).

### Custom EEPROM behavior (Python plugin)

1. Subclass `EEPROMDevice` in `eeprom_workbench/devices/`.
2. Register in `EEPROMDeviceRegistry._plugins`.
3. Set `"plugin": "your_plugin_key"` in the device JSON.

## How to Add a New Programmer

1. Create `eeprom_workbench/drivers/<name>/driver.py`.
2. Subclass `ProgrammerDriver` — implement `connect`, `disconnect`, `scan`, `read`, `write`, `configure_device`.
3. Register in `ProgrammerRegistry._plugins`.
4. Add the key to settings UI via `ProgrammerRegistry.keys()` (automatic).
5. Document USB IDs, environment variables, and dependencies in the driver module header.

Never import Blinka from GUI or services—only from the driver module.

## How to Add a New Profile

1. Add `profiles/<name>.json` with:
   - `key`, `name`, `device_key`, `version`, `description`
   - `fields[]` for structured layout (future UI)
   - `production_steps[]` with `operation` in `scan`, `erase`, `write`, `verify`, `backup`
2. Reload configuration or restart.
3. Set `"active_profile"` in `settings.json` or call `MainWindow.select_profile(key)` from future UI.

## How to Add a New Tab

1. Add `TabDefinition` entry in `eeprom_workbench/config/tabs.py`.
2. Create `eeprom_workbench/gui/<name>_tab.py` as `QWidget`:
   - Accept `window` (MainWindow) in `__init__`
   - Implement `refresh()` if displaying image data
   - Implement `hardware_state_changed(event)` if connection-dependent
3. Register the class in `MainWindow._build_tabs()` `factories` dict keyed by tab `key`.
4. Follow [LAYERS.md](LAYERS.md)—no direct hardware from the tab except via workers/services.

## How to Add a New Verification Method

| Type | Where to extend |
|------|-----------------|
| Byte/CRC report | `VerificationService` in `services/verification_service.py` |
| Hardware readback | `EEPROMDevice.verify` or production step `operation` |
| UI entry point | New button/slot on `ProgrammerTab` or `ToolsTab` using worker + service |

Keep comparison logic in services; keep I2C reads in device plugins inside workers.

## How to Debug Communication Issues

1. **Logs:** `logs/eeprom_workbench.log` — set logging level in Settings tab.
2. **Connection:** Confirm `BLINKA_MCP2221=1` and single MCP2221 on USB; read `DeviceTab` connection error details.
3. **Scan:** Run **Scan Bus** — empty table means no ACK on configured addresses.
4. **Address mismatch:** Compare scan addresses to `device_definitions` `addresses` array.
5. **Write failures:** Check `write_delay_ms` and `page_size`; AT24 devices require page-aligned writes (handled in `GenericI2CEEPROM`).
6. **Retries:** Increase `retries` in device JSON if bus is noisy.
7. **Threading:** If UI freezes, an operation may be running on the main thread—move to `WorkerThread`.

Enable DEBUG logging temporarily in `settings.json` or the Settings tab for verbose driver messages.

## How to Run Tests

There is **no automated test suite** in the repository today. Validation is manual:

1. Connect MCP2221
2. Scan bus and confirm expected device label
3. Read EEPROM → export HEX → verify file
4. Write known pattern → read back → verify PASS
5. Production flow PASS/FAIL on sample profile

When adding pytest later, place tests under `tests/` and mock `ProgrammerDriver`—never require hardware in unit tests.

## How to Build the Executable

```powershell
pip install pyinstaller
pyinstaller eeprom_workbench.spec
```

Output: `dist/EEPROM Workbench/` with bundled `profiles/` and `device_definitions/`.

Run the executable from its directory so `settings.json` and `logs/` resolve beside the binary.

## Code Style and Documentation

- Module docstring at top of every `.py` file (see existing headers).
- Comment non-obvious hardware constraints, not obvious Python syntax.
- Follow [ARCHITECTURE_RULES.md](ARCHITECTURE_RULES.md) in code review.

## Key Entry Points for Reading Code

| Goal | Start here |
|------|------------|
| Application bootstrap | `eeprom_workbench/main.py` |
| Wiring | `eeprom_workbench/gui/main_window.py` |
| EEPROM R/W | `services/eeprom_service.py` → `devices/generic_i2c_eeprom.py` |
| USB/I2C | `drivers/mcp2221/driver.py` |
| Byte model | `models/eeprom_image.py` |
| Background work | `workers/base_worker.py` |

## Getting Help

Read [ARCHITECTURE.md](ARCHITECTURE.md) first (~30 minutes), then [DATA_FLOW.md](DATA_FLOW.md) and [THREADING.md](THREADING.md) (~15 minutes). You should be able to trace a read operation from button click to I2C within one hour.

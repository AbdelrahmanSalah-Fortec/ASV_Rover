# Architecture Rules

These rules are mandatory for contributions to EEPROM Workbench. They preserve threading safety, a single byte image, and testable layer boundaries. Code review should reject changes that violate them.

## Dependency Rules

**Rule 1:** The GUI layer may call services, workers, models, configuration loaders, and registries. It must not call Blinka, `busio`, or raw `programmer.read`/`write` except indirectly through user actions that start workers.

**Rule 2:** The service layer may call device plugins, models, and utilities. It must not import PySide6 widgets or dialogs.

**Rule 3:** The hardware/driver layer must never call the GUI layer. Drivers raise exceptions; the GUI catches and displays them.

**Rule 4:** Workers must never create widgets, show dialogs, or update Qt views. Workers emit Qt signals; the main thread updates the UI.

**Rule 5:** `EEPROMImage` is the single source of truth for EEPROM byte content in the application. Views must not maintain independent mutable copies of the full image.

**Rule 6:** All hardware access to the I2C bus must occur through `ProgrammerDriver` implementations. EEPROM algorithms must go through `EEPROMDevice` plugins.

**Rule 7:** No direct MCP2221 or Blinka access outside `eeprom_workbench/drivers/mcp2221/`. New programmers get their own driver subpackage.

**Rule 8:** All user-visible errors must be surfaced on the GUI thread—typically via `QMessageBox` in tab slots connected to `WorkerThread.failed` or connect handlers.

## Data Rules

**Rule 9:** Apply `EEPROMImage.replace`, `set_byte`, and `resize` only on the main GUI thread unless a future design explicitly documents thread-safe model APIs (none today).

**Rule 10:** `EEPROMService.read` returns bytes in `OperationResult`; it does not mutate `EEPROMImage`. The caller on the GUI thread applies updates.

**Rule 11:** `HardwareState` is the single source of truth for `connected` and scan results. Clear scan data on disconnect and before each new scan.

## Configuration Rules

**Rule 12:** EEPROM geometry (size, pages, addresses) lives in `device_definitions/*.json`, not hard-coded in GUI code.

**Rule 13:** Production sequences live in `profiles/*.json` under `production_steps`. Do not hard-code step order in Python except the interpreter in `ToolsTab`.

**Rule 14:** Hot reload must go through `DefinitionLoader` and `MainWindow.reload_configuration()` so `AppContext` and scanner device maps stay consistent.

## Plugin Rules

**Rule 15:** New programmer types register in `ProgrammerRegistry._plugins` and implement `ProgrammerDriver`.

**Rule 16:** New EEPROM device types register in `EEPROMDeviceRegistry._plugins` and reference their key from device JSON `plugin` field.

**Rule 17:** Driver `connect()` must fail with `HardwareConnectionError` when hardware is unavailable—no silent simulation mode.

## Worker Rules

**Rule 18:** Long-running EEPROM or bus operations use `WorkerThread` (or a thin subclass). Connect/disconnect may remain on the GUI thread but scan/read/write/erase/production must not block the event loop.

**Rule 19:** Progress reporting uses the `ProgressCallback` signature `(done, total, message)` and maps to the worker `progress` signal.

## Verification Rules

**Rule 20:** File-vs-image verification uses `VerificationService` on the GUI thread with bytes from disk and `EEPROMImage`.

**Rule 21:** Hardware verification reads the chip through `EEPROMDevice.verify` or `read_full` inside a worker.

## Documentation Rules

**Rule 22:** New modules include a module docstring (header) listing responsibilities, dependencies, and consumers.

**Rule 23:** Non-obvious hardware behavior (page boundaries, write delays, block addressing) requires an inline comment at the decision point.

## Quick Reference

```mermaid
flowchart TD
    GUI[GUI] -->|allowed| SVC[Services]
    GUI -->|allowed| WRK[Workers]
    WRK -->|allowed| SVC
    SVC -->|allowed| DEV[Devices]
    DEV -->|allowed| DRV[Drivers]
    DRV -.->|forbidden| GUI
    WRK -.->|forbidden| GUI
```

## Enforcement

When adding a feature, ask:

1. Which layer owns the new code?
2. Does it duplicate EEPROM bytes outside `EEPROMImage`?
3. Does it touch widgets from a worker?
4. Does it import Blinka outside the driver package?

If any answer is wrong, refactor before merging.

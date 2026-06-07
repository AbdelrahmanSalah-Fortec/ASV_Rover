# Layer Documentation

EEPROM Workbench enforces a strict top-down dependency direction. Each layer has explicit responsibilities and forbidden actions. Violations (for example, a worker showing a dialog) cause subtle bugs that only appear on hardware or under load.

## Layer Diagram

```mermaid
flowchart TB
    GUI[GUI Layer]
    WORK[Worker Layer]
    SVC[Service Layer]
    MOD[Model Layer]
    DEV[Device Plugins]
    DRV[Driver Plugins]
    UTIL[Utils]

    GUI --> WORK
    GUI --> SVC
    WORK --> SVC
    SVC --> DEV
    SVC --> MOD
    DEV --> DRV
    GUI --> MOD
    SVC --> UTIL
    MOD --> UTIL
```

---

## GUI Layer

**Location:** `eeprom_workbench/gui/`

### Responsibilities

- Display connection status, scan results, hex data, and operation progress
- Handle user interaction (buttons, file dialogs, settings)
- Subscribe to `HardwareState` and `EEPROMImage` model events
- Start worker threads and connect Qt signals to slots on the main thread
- Show `QMessageBox` for success, warning, and error outcomes

### Forbidden

- Direct EEPROM or I2C access (no `busio`, no `programmer.read`)
- Bypassing `EEPROMService` for read/write/erase
- Maintaining a second copy of EEPROM contents separate from `EEPROMImage`
- Blocking the main thread on hardware I/O

### Allowed imports

- `services.*`, `workers.*`, `models.*`, `config.*`, `drivers.registry`, `hardware.errors`

### Example owners

- `MainWindow` — composition root, tab factory, theme
- `DeviceTab` — connect/disconnect, scan worker
- `ProgrammerTab` — EEPROM operations via workers
- `HexEditorTab` — edits through `EEPROMImage.set_byte`
- `ToolsTab` — production flow worker
- `SettingsTab` — `settings.json` persistence

---

## Worker Layer

**Location:** `eeprom_workbench/workers/`

### Responsibilities

- Run blocking callables on a `QThread`
- Emit `progress`, `completed`, and `failed` Qt signals
- Invoke services, scanners, or device methods with a progress callback

### Forbidden

- Creating widgets (`QLabel`, `QTableWidget`, etc.)
- Showing dialogs (`QMessageBox`)
- Updating tables or progress bars directly (emit signals instead)
- Owning long-lived application state

### Allowed imports

- `services.*`, `hardware.i2c_scanner`, `PySide6.QtCore` (signals/thread only)

### Thread ownership

Workers **do not own** `EEPROMImage`. They return `OperationResult` with optional `data`; the GUI thread applies updates to the image.

---

## Service Layer

**Location:** `eeprom_workbench/services/`

### Responsibilities

- Application use cases: EEPROM operations, file import/export, verification, settings
- Validation (image size, connection prerequisites enforced in GUI)
- Orchestration between device plugins and models
- Centralized hardware connection state (`HardwareState`)

### Forbidden

- Widget manipulation or Qt GUI imports
- Direct USB/Blinka imports (delegated to drivers)

### Allowed imports

- `models.*`, `devices.*` (via injected instances), `hardware.eeprom_base` (progress type), `utils.*`

---

## Device Plugin Layer

**Location:** `eeprom_workbench/devices/`

### Responsibilities

- EEPROM-specific algorithms: paging, erase value, verify, retries
- Configure programmer driver for active `DeviceDefinition`
- Map JSON geometry to read/write loops

### Forbidden

- UI updates
- Reading `settings.json` directly (receive configuration via constructor)

### Allowed imports

- `drivers.base`, `config.definitions`, `hardware.eeprom_base`

---

## Driver Plugin Layer

**Location:** `eeprom_workbench/drivers/`

### Responsibilities

- Programmer connection lifecycle
- Raw I2C scan, read, write for a block address and offset
- Lazy import of vendor libraries (Blinka) on connect

### Forbidden

- GUI imports
- Knowledge of profiles or hex editor layout

### Allowed imports

- `config.definitions`, `models.device_info`, `hardware.errors`

---

## Hardware Helpers

**Location:** `eeprom_workbench/hardware/`

### Responsibilities

- Shared contracts (`ProgressCallback`, legacy `EEPROMBase`)
- `HardwareConnectionError` type
- `I2CScanner` — label raw scan results using device definitions

### Forbidden

- Qt imports
- Owering `EEPROMImage`

---

## Model Layer

**Location:** `eeprom_workbench/models/`

### Responsibilities

- Application state dataclasses
- `EEPROMImage` as single source of truth for bytes
- Observer notifications for view refresh

### Forbidden

- Hardware I/O
- Qt widgets

### Data ownership

Only `EEPROMImage` stores the authoritative byte array for the UI and programming flows. See [DATA_FLOW.md](DATA_FLOW.md).

---

## Configuration Layer

**Location:** `eeprom_workbench/config/`

### Responsibilities

- Load and parse JSON device definitions and profiles
- `AppContext` for active device/profile keys
- Static tab metadata (`APP_TABS`)

### Forbidden

- Hardware access

---

## Utils Layer

**Location:** `eeprom_workbench/utils/`

### Responsibilities

- Pure helpers: CRC32, Intel HEX, logging setup

### Forbidden

- Qt, hardware, or business orchestration

---

## Import Cheat Sheet

| From → To | GUI | Worker | Service | Device | Driver | Model |
|-----------|-----|--------|---------|--------|--------|-------|
| GUI | — | ✓ | ✓ | ✗* | registry only | ✓ |
| Worker | ✗ | — | ✓ | ✗ | ✗ | ✗ |
| Service | ✗ | ✗ | — | via injection | ✗ | ✓ |
| Device | ✗ | ✗ | ✗ | — | ✓ | ✓ |
| Driver | ✗ | ✗ | ✗ | ✗ | — | ✓ |

\* GUI uses `EEPROMDeviceRegistry` at the window level, not inside tabs for raw I/O.

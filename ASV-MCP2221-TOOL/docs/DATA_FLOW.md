# Data Flow and Ownership

This document defines where EEPROM byte data originates, who may modify it, and how it reaches the UI and hardware. Following these rules prevents desynchronized hex views, incorrect verify results, and race conditions between worker threads and the GUI.

## Core Principle

**`EEPROMImage` is the single source of truth** for in-application EEPROM contents. Views read from it; writes to hardware take a snapshot from it (or from a file loaded into it). No tab, worker, or service should keep an independent mutable copy of the full image.

## EEPROMImage Lifecycle

```mermaid
flowchart TD
    INIT[MainWindow creates EEPROMImage]
    SIZE[Size from active DeviceDefinition]
    FILL[Fill with erase_value]
    HW_READ[Hardware read via EEPROMService]
    FILE[File import via FileService]
    EDIT[Hex editor set_byte]
    PROD[Production source loaded to snapshot]
    WRITE[Hardware write]
    EXPORT[File export]

    INIT --> SIZE --> FILL
    HW_READ -->|image.replace| IMG[(EEPROMImage.data)]
    FILE -->|load_bin / load_hex| IMG
    EDIT -->|set_byte| IMG
    PROD -->|bytes in worker only| WRITE
    IMG -->|bytes snapshot| WRITE
    IMG --> EXPORT
```

### Creation

`MainWindow.__init__` constructs:

```python
EEPROMImage(size=active_device.size, fill_value=active_device.erase_value)
```

Profile or device changes call `image.resize()` when the device size changes.

### Mutation paths (GUI thread only)

| Action | API | Event emitted |
|--------|-----|---------------|
| Full replace after read | `image.replace(data)` | `image_replaced` |
| Device/profile resize | `image.resize(size, fill)` | `image_resized` |
| Hex cell edit | `image.set_byte(addr, value)` | `byte_changed` |
| Load file for write | `image.replace` before worker | `image_replaced` |
| Save to disk | `save_bin` / `save_hex` | `image_saved` |

### Read path (hardware → model)

```
EEPROM chip
    ↓  I2C
MCP2221Driver.read()
    ↓
GenericI2CEEPROM.read_full()
    ↓
EEPROMService.read()  → OperationResult(data=bytes)  [does not mutate image]
    ↓
ProgrammerTab._completed()  → image.replace(result.data)
    ↓
EEPROMImage.notify("image_replaced")
    ↓
MainWindow.refresh_image_views()  → HexEditorTab.refresh()
```

`EEPROMService.read` intentionally does **not** write into `self.image` so the service stays usable from workers without fighting GUI ownership. The tab applies the result on the main thread.

### Write path (model → hardware)

```
EEPROMImage.data (or explicit bytes argument)
    ↓
EEPROMService.write(data=...)
    ↓
GenericI2CEEPROM.write_full()  [page-by-page]
    ↓
MCP2221Driver.write()
    ↓
EEPROM chip
```

`WriteWorker` passes an explicit `bytes` snapshot captured before the thread starts.

### Verify paths

| Mode | Expected source | Actual source |
|------|-----------------|---------------|
| File vs image (EEPROM tab) | File on disk | `bytes(image.data)` |
| Hardware verify (device plugin) | Argument to `verify()` | `read_full()` from chip |
| Production verify step | Production source file snapshot | `read_full()` after write |

## HardwareState Data

Separate from byte content, `HardwareState` owns:

| Field | Owner | Writers |
|-------|-------|---------|
| `connected` | `HardwareState` | `set_connected`, `set_disconnected` |
| `detected_devices` | `HardwareState` | `set_scan_results`, cleared on disconnect/scan |
| `active_eeprom` | `HardwareState` | Label from first scan match |
| `last_scan` | `HardwareState` | Timestamp on scan complete |

Tabs **read** this state; they do not duplicate scan lists except for transient table display synchronized via `hardware_state_changed`.

## Configuration Data

| Data | Storage | Loaded by |
|------|---------|-----------|
| Device definitions | `device_definitions/*.json` | `DefinitionLoader` |
| Profiles | `profiles/*.json` | `DefinitionLoader` |
| User settings | `settings.json` | `ProjectService` |

`AppContext` holds references to loaded definitions; it does not hold EEPROM bytes.

## Ownership Matrix

| Data | Single owner | May read | May modify |
|------|--------------|----------|------------|
| EEPROM bytes | `EEPROMImage` | GUI tabs, `FileService`, services (read-only snapshot) | GUI thread only (`replace`, `set_byte`, `resize`) |
| Connection/scan | `HardwareState` | All tabs | `DeviceTab`, `MainWindow` via service methods |
| Programmer handle | `MainWindow.driver` | Services via `eeprom` device | `MainWindow.select_programmer` |
| Active profile/device | `AppContext` | All tabs | `MainWindow.reload_configuration`, `select_profile` |
| Worker `OperationResult.data` | Transient | GUI slot on `completed` | Worker creates; GUI consumes once |

## Anti-Patterns

```text
❌ HexEditorTab keeps self._local_copy = bytearray(...)
❌ Worker calls image.replace() directly
❌ ProgrammerTab stores last_read without updating EEPROMImage
❌ Verification compares against a stale buffer not tied to image events
```

```text
✅ HexEditorTab reads window.image.get_byte()
✅ Worker returns bytes in OperationResult; tab calls replace on main thread
✅ All views subscribe or refresh on image_replaced / byte_changed
```

## File Import/Export Flow

```
Disk (.bin / .hex / .csv)
    ↓
FileService.import_* / export_*
    ↓
EEPROMImage.load_* / save_*
    ↓
notify(...) → GUI refresh
```

CSV export is derived from `image.data` only; it does not read hardware directly.

## Production Mode Snapshot

`ToolsTab` reads the source file into `image_snapshot` **before** starting the worker. The worker uses that immutable `bytes` for erase/write/verify steps. The on-screen `EEPROMImage` is not automatically updated unless a future step adds that behavior—operators should not assume the hex view reflects production source until they load it explicitly.

## Related Rules

See [ARCHITECTURE_RULES.md](ARCHITECTURE_RULES.md) Rule 5 and Rule 8.

# Threading Model

EEPROM Workbench uses Qt's main thread for all UI and a `QThread` subclass (`WorkerThread`) for blocking hardware and file operations. This document explains thread ownership, signal flow, and common mistakes.

## Threads

| Thread | Role | Examples |
|--------|------|----------|
| **Main GUI thread** | Qt event loop, widgets, dialogs, `EEPROMImage` updates | `MainWindow`, all tabs |
| **Worker threads** | One `QThread` per active operation | `ScanWorker`, `WriteWorker`, generic `WorkerThread` |

There is no thread pool; each operation starts a new worker instance. Only one worker per tab is typically held in `self.worker`.

## Architecture

```mermaid
flowchart LR
    subgraph Main["Main Thread"]
        UI[Tabs / MainWindow]
        IMG[EEPROMImage]
    end

    subgraph BG["Worker Thread"]
        RUN[WorkerThread.run]
        SVC[Service / Scanner / Device]
    end

    UI -->|start| RUN
    RUN --> SVC
    RUN -->|Signal::progress| UI
    RUN -->|Signal::completed| UI
    RUN -->|Signal::failed| UI
    UI --> IMG
```

## Signal Flow

`WorkerThread` defines three Qt signals (`eeprom_workbench/workers/base_worker.py`):

| Signal | Arguments | Emitted when |
|--------|-----------|--------------|
| `progress` | `done: int, total: int, message: str` | Progress callback from service/device |
| `completed` | `result: object` | Callable returns (often `OperationResult`) |
| `failed` | `text: str` | Uncaught exception; includes short traceback |

### Wiring pattern (GUI thread)

```python
worker = WorkerThread(action)
worker.progress.connect(self._progress)      # update QProgressBar
worker.completed.connect(self._completed)  # image.replace, QMessageBox
worker.failed.connect(self._failed)          # QMessageBox.critical
worker.start()
```

Qt **queued connections** deliver cross-thread signals to slots on the main thread—slots must still only touch widgets, not assume they run on the worker.

## Model Events vs Qt Signals

| Mechanism | Thread | Use |
|-----------|--------|-----|
| `Observable.notify` | Caller thread | `EEPROMImage`, `HardwareState` |
| Qt `Signal` | Emitted from worker; slots on main | Worker progress/completion |

`EEPROMImage.notify` from a worker thread would be unsafe for direct GUI subscribers. Current design: workers do not mutate `EEPROMImage`; the GUI applies results in `completed` slots.

## Safe Operations

### On main thread

- Create and show widgets
- `QMessageBox.information` / `warning` / `critical`
- `EEPROMImage.replace`, `set_byte`, `resize`
- `HardwareState.set_connected`, `set_scan_results`
- Connect/disconnect programmer (`driver.connect()` in `DeviceTab` runs on main thread today—acceptable for connect UX; long I/O uses workers for scan/read/write)

### On worker thread

- `EEPROMService.read/write/erase` with progress callback
- `I2CScanner.scan()`
- `GenericI2CEEPROM` I2C operations via driver
- Building `OperationResult` or plain Python data to return

## Unsafe Operations

| Action | Why |
|--------|-----|
| Worker modifies `QLabel` | Qt widgets are not thread-safe |
| Worker shows `QMessageBox` | Dialogs must run on GUI thread |
| Worker updates `QTableWidget` | Same as above |
| Worker calls `image.replace` | Observers may refresh GUI off-thread |
| Main thread blocks in `read_full()` | Freezes UI during long EEPROM read |

## Common Mistakes

```text
❌ Worker modifies QLabel
❌ Worker shows QMessageBox
❌ Worker updates table
❌ Worker subscribes to EEPROMImage and refreshes hex view
❌ Calling busio from multiple threads without driver lock discipline
```

```text
✅ Worker emits progress signal
✅ GUI thread slot updates widgets
✅ GUI thread applies OperationResult to EEPROMImage
✅ One worker instance per operation; wait for completed/failed before starting another
```

## Progress Callback

`ProgressCallback = Callable[[int, int, str], None]` is passed from the worker into services/devices. Implementations call `WorkerThread._emit_progress`, which emits the Qt `progress` signal.

Device plugins sleep `write_delay_ms` between pages on the worker thread—this is intentional and must not run on the GUI thread.

## Scan Worker

`ScanWorker` runs `I2CScanner.scan()` off the main thread. Results return as `list[tuple[int, str]]` to `DeviceTab._scan_complete`, which updates `HardwareState` and the table on the main thread.

## Read Worker

`ReadWorker` exists but is **not wired** in the GUI; `ProgrammerTab` uses a generic `WorkerThread` lambda instead. Prefer one pattern when adding new operations.

## Disconnect and Race Conditions

If the user disconnects during an active worker:

- Worker may still complete or fail with I2C errors
- `failed` handler should clear pending UI state (see `_pending_export_path` reset in `ProgrammerTab`)

Avoid starting a second worker until the first emits `completed` or `failed`.

## Debugging Thread Issues

1. Confirm slots only update UI—grep for `QMessageBox` inside `workers/`
2. Log thread id in a slot: `QThread.currentThread() == QApplication.instance().thread()`
3. Use Qt Creator or `QT_LOGGING_RULES` for signal tracing if hangs occur after worker completion

## Related Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) — event flow
- [ARCHITECTURE_RULES.md](ARCHITECTURE_RULES.md) — Rules 4, 8

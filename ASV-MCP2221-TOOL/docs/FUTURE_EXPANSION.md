# Future Expansion Plan

This document records intentional extension points in EEPROM Workbench. None of these are required for current operation; they guide roadmap decisions and help contributors place new code correctly.

## Extension Point Overview

```mermaid
mindmap
  root((EEPROM Workbench))
    Hardware
      New programmers
      New EEPROM families
    Configuration
      Profile types
      Structured field UI
    Features
      Export formats
      Batch programming
      Manufacturing mode
      Cloud sync
      Reverse engineering
```

---

## New EEPROM Families

**Current:** `generic_i2c_eeprom` handles page-oriented I2C EEPROMs via JSON.

**Extension:**

- Add device JSON under `device_definitions/`
- Or implement `EEPROMDevice` subclass for SPI, Microwire, or dual-interface parts
- Register plugin key in `EEPROMDeviceRegistry`

**Considerations:** Different erase semantics, security registers, or block protection may need new service methods (e.g. `write_protected_region`).

---

## New Programmers

**Current:** `mcp2221` only.

**Extension:**

- New package under `drivers/<vendor>/driver.py`
- Register in `ProgrammerRegistry`
- Settings `programmer_plugin` key

**Considerations:** FT232H, CH341, or vendor DLLs may need different lazy-import and error types. Maintain Rule 7: no Blinka outside driver packages.

---

## New Profile Types

**Current:** Single `ProfileDefinition` schema with `fields` and `production_steps`.

**Future profile types might include:**

| Type | Use case |
|------|----------|
| `development` | Relaxed verify, extra logging steps |
| `manufacturing` | Strict PASS/FAIL, barcode hooks, audit IDs |
| `calibration` | Writable calibration blocks only |

**Extension:** Version field in profile JSON + loader factory, or separate folders `profiles/manufacturing/`.

**UI gap:** `fields[]` are parsed but not shown in a dedicated structured tab—prime location for a new GUI tab.

---

## New Export Formats

**Current:** BIN, Intel HEX, CSV via `FileService`.

**Extension:**

- Add methods on `FileService` (e.g. SREC, ELF segment, C array header)
- Wire menu actions on `ProgrammerTab` or `HexEditorTab`
- Keep all encoding logic in `utils/` where possible

---

## Cloud Synchronization

**Not implemented.** Potential design:

- Optional service `cloud_sync_service.py` uploading `EEPROMImage` checksums or anonymized verify reports
- Must not block GUI; use worker + HTTPS client
- Secrets in environment or user config, never committed

**Risks:** Data privacy, offline manufacturing floors—feature flag required.

---

## Batch Programming

**Not implemented.** Potential design:

- Queue of source files + serial port labels
- Worker orchestration service iterating profiles
- UI: new tab or manufacturing wizard

**Dependencies:** Stable error recovery, logging per board ID, `HardwareState` per session reset.

---

## Manufacturing Mode

**Partial:** `ToolsTab` runs `production_steps` from profile.

**Future enhancements:**

- Operator barcode scan before START
- Lock settings and profile switching
- Automatic log archive per unit
- NFC/label printer integration via plugin hook

**Extension:** `production_steps` operation types (`label_print`, `delay`, `prompt`) interpreted by `ToolsTab` or dedicated `ManufacturingService`.

---

## Reverse Engineering Tools

**Not implemented.** Potential features:

- Diff two images with highlight map
- Entropy / blank region detection
- Annotate unknown regions atop profile `fields`

**Placement:** New `tools/` service subpackage or tab under `gui/` using only `EEPROMImage`—no hardware required.

---

## Structured Field Editor

**Data ready:** `ProfileFieldDefinition` in JSON.

**UI work:**

- Table bound to `EEPROMImage` slices by address/length
- Type-aware editors (ASCII, hex, BCD)
- Validate on `set_byte` / bulk replace

---

## Automated Testing

**Gap:** No `tests/` directory.

**Recommended:**

- Mock `ProgrammerDriver` with RAM-backed fake EEPROM
- pytest for `VerificationService`, `intel_hex_to_bytes`, `GenericI2CEEPROM` paging math
- Optional hardware integration test marked `@pytest.mark.hardware`

---

## Plugin Discovery (Dynamic Entry Points)

**Current:** Static dict in registries.

**Future:** `importlib.metadata` entry points group `eeprom_workbench.programmers` for third-party wheels without forking core.

---

## Multi-Language UI

**Current:** English strings in GUI code.

**Future:** Qt linguist `.ts` files; no architecture change required.

---

## Priority Suggestion

| Priority | Item | Effort |
|----------|------|--------|
| High | Structured field tab from profile `fields` | Medium |
| High | pytest + mock driver | Medium |
| Medium | Profile picker in UI (`select_profile`) | Low |
| Medium | Batch programming queue | High |
| Low | Cloud sync | High |
| Low | Reverse engineering tab | Medium |

When implementing any item, update [ARCHITECTURE.md](ARCHITECTURE.md) and [ARCHITECTURE_RULES.md](ARCHITECTURE_RULES.md) if layer boundaries change.

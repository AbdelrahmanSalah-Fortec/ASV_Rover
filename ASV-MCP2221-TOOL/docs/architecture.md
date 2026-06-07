# Architecture (legacy short reference)

The full architecture documentation lives in **[ARCHITECTURE.md](ARCHITECTURE.md)** and the supporting guides below.

## Documentation index

| Document | Topic |
|----------|--------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | System purpose, layers, plugins, flows, diagrams |
| [LAYERS.md](LAYERS.md) | GUI, worker, service, hardware responsibilities |
| [DATA_FLOW.md](DATA_FLOW.md) | EEPROMImage ownership and lifecycle |
| [THREADING.md](THREADING.md) | Qt threads, signals, common mistakes |
| [ARCHITECTURE_RULES.md](ARCHITECTURE_RULES.md) | Mandatory dependency and data rules |
| [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) | Repository tree and import rules |
| [DEVELOPER_GUIDE.md](DEVELOPER_GUIDE.md) | Setup, extension how-tos, debugging |
| [FUTURE_EXPANSION.md](FUTURE_EXPANSION.md) | Planned extension points |

## One-paragraph summary

EEPROM Workbench uses a thin Qt GUI, `QThread` workers for blocking I/O, services for use cases, JSON-driven device/profile configuration, programmer and EEPROM plugin registries, and `EEPROMImage` as the single source of truth for byte data. Hardware access is confined to `drivers/mcp2221`.

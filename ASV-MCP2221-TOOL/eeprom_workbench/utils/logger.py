"""
logger.py

Application-wide logging configuration.

Responsibilities:
* Rotating file handler under logs/eeprom_workbench.log
* Console handler with shared formatter

Does NOT:
* Read settings.json log level (basicConfig INFO at startup)

Depends on:
* logging, pathlib

Used by:
* eeprom_workbench.main.main
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def configure_logging() -> None:
    """Configure application-wide rotating logs."""
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    handler = RotatingFileHandler(log_dir / "eeprom_workbench.log", maxBytes=1_000_000, backupCount=5)
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[handler, logging.StreamHandler()])

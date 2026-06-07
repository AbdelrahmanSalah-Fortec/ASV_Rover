"""
main.py (repository root)

Thin launcher delegating to eeprom_workbench.main for development and PyInstaller.
"""

from eeprom_workbench.main import main


if __name__ == "__main__":
    main()

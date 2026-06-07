# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all
from pathlib import Path

board_json = (
    Path('.venv')
    / 'Lib'
    / 'site-packages'
    / 'board_imports.json'
)

datas = [
    ('device_definitions', 'device_definitions'),
    ('profiles', 'profiles'),
    ('eeprom_workbench/assets', 'eeprom_workbench/assets'),
    (str(board_json), '.'),
]

binaries = []
hiddenimports = []

for pkg in [
    "adafruit_blinka",
    "adafruit_platformdetect",
    "board",
    "busio",
    "adafruit_bus_device",
]:
    d, b, h = collect_all(pkg)

    datas += d
    binaries += b
    hiddenimports += h


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='ASV EEPROM Workbench',
    icon='eeprom_workbench/assets/icons/app_icon.ico',
    debug=False,
    console=False,
)
# -*- mode: python ; coding: utf-8 -*-
"""Cross-platform PyInstaller spec for FX-991EX Omni Studio (Windows / Linux x64+ARM64+ARMv6 / macOS)."""

import importlib.util
import sys
from pathlib import Path

block_cipher = None
ROOT = Path(SPECPATH)

HAS_PYSIDE6 = importlib.util.find_spec("PySide6") is not None
HAS_PYQT6 = importlib.util.find_spec("PyQt6") is not None

if HAS_PYSIDE6:
    qt_hidden = ["PySide6.QtCore", "PySide6.QtGui", "PySide6.QtWidgets"]
    qt_excludes = [
        "PyQt6",
        "PyQt5",
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtWebEngineQuick",
        "PySide6.Qt3DCore",
        "PySide6.Qt3DRender",
        "PySide6.Qt3DInput",
        "PySide6.Qt3DLogic",
        "PySide6.Qt3DExtras",
        "PySide6.QtMultimedia",
        "PySide6.QtMultimediaWidgets",
        "PySide6.QtQml",
        "PySide6.QtQuick",
        "PySide6.QtQuickWidgets",
        "PySide6.QtPdf",
        "PySide6.QtPdfWidgets",
        "PySide6.QtBluetooth",
        "PySide6.QtNfc",
        "PySide6.QtPositioning",
        "PySide6.QtSensors",
        "PySide6.QtSerialPort",
        "PySide6.QtSql",
        "PySide6.QtTest",
    ]
elif HAS_PYQT6:
    qt_hidden = ["PyQt6.QtCore", "PyQt6.QtGui", "PyQt6.QtWidgets", "PyQt6.sip"]
    qt_excludes = [
        "PySide6",
        "PyQt5",
        "PyQt6.QtWebEngineCore",
        "PyQt6.QtWebEngineWidgets",
        "PyQt6.Qt3DCore",
        "PyQt6.QtMultimedia",
        "PyQt6.QtQml",
        "PyQt6.QtQuick",
        "PyQt6.QtSql",
        "PyQt6.QtTest",
    ]
else:
    raise RuntimeError("Neither PySide6 nor PyQt6 is installed in the build environment.")

a = Analysis(
    [str(ROOT / "run.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=[],
    hiddenimports=qt_hidden
    + [
        "matplotlib.backends.backend_qtagg",
        "matplotlib.backends.backend_agg",
        "mpl_toolkits.mplot3d",
        "scipy.stats",
        "scipy.special._cdflib",
        "sympy",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=qt_excludes
    + [
        "tkinter",
        "IPython",
        "jupyter",
        "pytest",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

import os

ONEDIR = os.environ.get("FX991EX_ONEDIR") == "1"

if sys.platform == "darwin":
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="FX991EX-Omni",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        strip=False,
        upx=False,
        name="FX991EX-Omni",
    )
    app = BUNDLE(
        coll,
        name="FX991EX-Omni.app",
        icon=None,
        bundle_identifier="com.fx991ex.omni",
    )
elif ONEDIR:
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="FX991EX-Omni",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        strip=False,
        upx=False,
        name="FX991EX-Omni",
    )
else:
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.zipfiles,
        a.datas,
        [],
        name="FX991EX-Omni",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,
    )

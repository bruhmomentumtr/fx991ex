"""Application entrypoint for FX-991EX Omni Studio."""

from __future__ import annotations

import os
import sys

# Ensure Matplotlib uses QtAgg backend cleanly when packaged with PyInstaller
os.environ.setdefault("MPLBACKEND", "QtAgg")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from .ui.main_window import MainWindow  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName("FX-991EX Omni Studio")
    app.setOrganizationName("FX991EX")

    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

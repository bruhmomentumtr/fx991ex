"""Offscreen PySide6 GUI smoke tests verifying MainWindow, all 10 modes, LaTeX rendering & themes."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("MPLBACKEND", "QtAgg")

from PySide6.QtWidgets import QApplication

from fx991ex.ui.main_window import MainWindow
from fx991ex.ui.math_render import render_latex_pixmap


def test_latex_renderer_offline() -> None:
    _app = QApplication.instance() or QApplication([])
    pix = render_latex_pixmap(r"\frac{-b \pm \sqrt{b^2 - 4ac}}{2a}", color="#F1F5F9")
    assert pix is not None
    assert not pix.isNull()
    assert pix.width() > 20 and pix.height() > 10


def test_main_window_all_modes_and_queries() -> None:
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.show()
    app.processEvents()

    # Switch through all 10 studio modes cleanly
    for idx in range(win.stack.count()):
        win.switch_mode(idx)
        app.processEvents()
        assert win.stack.currentIndex() == idx

    # Return to Smart Calculate and run a real Photomath/Wolfram query
    win.switch_mode(0)
    win.smart_view.run_query("x^2 - 5x + 6 = 0")
    app.processEvents()
    assert win.smart_view._last_response is not None
    assert win.smart_view._last_response.error is None
    assert len(win.smart_view._last_response.steps) >= 4

    # Toggle Light/Dark theme and TR/EN language without errors
    win._toggle_theme()
    app.processEvents()
    win._toggle_language()
    app.processEvents()
    win._toggle_theme()
    win._toggle_language()
    app.processEvents()

    # Trigger keypad insert
    win.smart_view.keypad.insert_text.emit("sin(30)")
    assert "sin(30)" in win.smart_view.input_edit.text()

    win.close()

"""Offscreen PySide6 GUI smoke tests verifying MainWindow, VisualMathEditor, all 10 modes & themes."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("MPLBACKEND", "QtAgg")

from fx991ex.ui.main_window import MainWindow
from fx991ex.ui.math_render import render_latex_pixmap
from fx991ex.ui.qt_compat import QApplication


def test_latex_renderer_offline() -> None:
    _app = QApplication.instance() or QApplication([])
    pix = render_latex_pixmap(r"\frac{-b \pm \sqrt{b^2 - 4ac}}{2a}", color="#F1F5F9")
    assert pix is not None
    assert not pix.isNull()
    assert pix.width() > 20 and pix.height() > 10


def test_main_window_all_modes_and_visual_editor() -> None:
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.show()
    app.processEvents()

    # Switch through all 10 studio modes cleanly
    for idx in range(win.stack.count()):
        win.switch_mode(idx)
        app.processEvents()
        assert win.stack.currentIndex() == idx

    # Return to Smart Calculate and test 2D VisualMathEditor templates + solving
    win.switch_mode(0)
    ed = win.smart_view.editor
    ed.clear()
    ed.insert_template("int_def")
    ed.insert_char("0")
    ed.navigate("up")
    ed.insert_char("π")
    ed.navigate("right")
    ed.insert_template("fn:sin")
    ed.insert_char("x")
    win.smart_view.solve_current()
    app.processEvents()

    assert win.smart_view._last_response is not None
    assert win.smart_view._last_response.error is None
    assert win.smart_view._last_response.summary_text == "2"

    # Load LaTeX directly into visual boxes & check Photomath action pills appear
    ed.set_from_latex(r"x^{2} - 5x + 6")
    app.processEvents()
    assert win.smart_view.action_pills_bar.isVisible()

    # Trigger keypad 2D template and D-pad signals
    win.smart_view.keypad.template_triggered.emit("frac")
    win.smart_view.keypad.insert_char.emit("2")
    win.smart_view.keypad.nav_triggered.emit("down")
    win.smart_view.keypad.insert_char.emit("3")
    app.processEvents()
    assert r"\frac" in ed.to_latex()

    # Toggle Light/Dark theme and TR/EN language without errors
    win._toggle_theme()
    app.processEvents()
    win._toggle_language()
    app.processEvents()
    win._toggle_theme()
    win._toggle_language()
    app.processEvents()

    win.close()

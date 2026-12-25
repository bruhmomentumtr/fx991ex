"""Main Desktop Window for FX-991EX Omni Studio."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..core.calculator import ScientificCalculator
from ..core.history import HistoryManager
from ..core.smart_solver import SmartSolver
from ..i18n import get_lang, set_lang, tr
from .theme import build_stylesheet, set_theme
from .views.calculus_view import CalculusView
from .views.complex_base_view import ComplexBaseView
from .views.equation_view import EquationView
from .views.graph_table_view import GraphTableView
from .views.history_view import HistoryView
from .views.matrix_vector_view import MatrixVectorView
from .views.smart_calc_view import SmartCalcView
from .views.spreadsheet_view import SpreadsheetView
from .views.stats_dist_view import StatsDistView
from .views.tools_view import ToolsView


class MainWindow(QMainWindow):
    """FX-991EX Omni Studio main application window."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"FX-991EX Omni Studio v{__version__} — ClassWiz + Photomath + WolframAlpha")
        self.resize(1340, 840)
        self.setMinimumSize(1020, 660)

        self.calc = ScientificCalculator()
        self.solver = SmartSolver(self.calc)
        self.history = HistoryManager()
        self._dark_mode = True

        central = QWidget()
        self.setCentralWidget(central)
        outer = QHBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # --- Left Sidebar (Casio ClassWiz 10-Mode Studio Navigation) ---
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(248)
        sb_lay = QVBoxLayout(sidebar)
        sb_lay.setContentsMargins(12, 16, 12, 14)
        sb_lay.setSpacing(6)

        brand = QLabel("FX-991EX OMNI")
        brand.setStyleSheet("font-size: 18px; font-weight: 900; letter-spacing: 0.8px;")
        sb_lay.addWidget(brand)

        sub = QLabel(tr("app_subtitle"))
        sub.setObjectName("Muted")
        sb_lay.addWidget(sub)
        sb_lay.addSpacing(10)

        self._nav_items: list[tuple[str, str, str]] = [
            ("⚡", "mode_smart", "mode_smart_sub"),
            ("∑", "mode_equation", "mode_equation_sub"),
            ("∫", "mode_calculus", "mode_calculus_sub"),
            ("📈", "mode_graph", "mode_graph_sub"),
            ("▦", "mode_matrix", "mode_matrix_sub"),
            ("📊", "mode_stats", "mode_stats_sub"),
            ("ℂ", "mode_complex_base", "mode_complex_base_sub"),
            ("⊞", "mode_spreadsheet", "mode_spreadsheet_sub"),
            ("⚛", "mode_tools", "mode_tools_sub"),
            ("🕘", "mode_history", "mode_history_sub"),
        ]

        self._nav_buttons: list[QPushButton] = []
        for idx, (icon, key, sub_key) in enumerate(self._nav_items):
            btn = QPushButton(f" {icon}  {tr(key).replace('&', '&&')}")
            btn.setObjectName("NavBtn")
            btn.setToolTip(f"{tr(key)} — {tr(sub_key)} (Ctrl+{idx + 1 if idx < 9 else 0})")
            btn.clicked.connect(lambda _c=False, i=idx: self.switch_mode(i))
            sb_lay.addWidget(btn)
            self._nav_buttons.append(btn)

            # Register Ctrl+1..Ctrl+0 shortcuts
            sc_num = str(idx + 1) if idx < 9 else "0"
            act = QAction(self)
            act.setShortcut(QKeySequence(f"Ctrl+{sc_num}"))
            act.triggered.connect(lambda _c=False, i=idx: self.switch_mode(i))
            self.addAction(act)

        sb_lay.addStretch()

        ver_lbl = QLabel(f"ClassWiz CAS Engine v{__version__}")
        ver_lbl.setObjectName("Muted")
        ver_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sb_lay.addWidget(ver_lbl)
        outer.addWidget(sidebar)

        # --- Right Area: Top Bar + Stacked Mode Views ---
        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(0)

        topbar = QFrame()
        topbar.setObjectName("TopBar")
        topbar.setFixedHeight(52)
        tb_lay = QHBoxLayout(topbar)
        tb_lay.setContentsMargins(16, 6, 16, 6)
        tb_lay.setSpacing(10)

        self.mode_title_lbl = QLabel(tr("mode_smart"))
        self.mode_title_lbl.setStyleSheet("font-size: 15px; font-weight: 800;")
        tb_lay.addWidget(self.mode_title_lbl)

        self.mode_sub_lbl = QLabel(tr("mode_smart_sub"))
        self.mode_sub_lbl.setObjectName("Muted")
        tb_lay.addWidget(self.mode_sub_lbl)
        tb_lay.addStretch()

        # Angle mode selector (Casio DEG / RAD / GRAD)
        self.angle_combo = QComboBox()
        self.angle_combo.addItems(["DEG", "RAD", "GRAD"])
        self.angle_combo.setToolTip("Angle Unit (DEG / RAD / GRAD)")
        self.angle_combo.currentTextChanged.connect(self._on_angle_changed)
        tb_lay.addWidget(self.angle_combo)

        # Format selector (NORM / FIX / SCI / ENG)
        self.fmt_combo = QComboBox()
        self.fmt_combo.addItems(["NORM", "FIX", "SCI", "ENG"])
        self.fmt_combo.setToolTip("Display Format (NORM / FIX / SCI / ENG)")
        self.fmt_combo.currentTextChanged.connect(self._on_fmt_changed)
        tb_lay.addWidget(self.fmt_combo)

        # Language switcher (TR / EN)
        self.lang_btn = QPushButton("TR / EN")
        self.lang_btn.setToolTip("Switch Turkish / English")
        self.lang_btn.clicked.connect(self._toggle_language)
        tb_lay.addWidget(self.lang_btn)

        # Theme switcher (Dark / Light)
        self.theme_btn = QPushButton("☀ Light")
        self.theme_btn.clicked.connect(self._toggle_theme)
        tb_lay.addWidget(self.theme_btn)

        right_col.addWidget(topbar)

        # Stacked Views
        self.stack = QStackedWidget()
        self.smart_view = SmartCalcView(self.calc, self.solver, self.history)
        self.equation_view = EquationView()
        self.calculus_view = CalculusView()
        self.graph_view = GraphTableView()
        self.matrix_view = MatrixVectorView()
        self.stats_view = StatsDistView()
        self.complex_base_view = ComplexBaseView()
        self.spreadsheet_view = SpreadsheetView()
        self.tools_view = ToolsView()
        self.history_view = HistoryView(self.history)

        for view in [
            self.smart_view,
            self.equation_view,
            self.calculus_view,
            self.graph_view,
            self.matrix_view,
            self.stats_view,
            self.complex_base_view,
            self.spreadsheet_view,
            self.tools_view,
            self.history_view,
        ]:
            self.stack.addWidget(view)

        # Cross-view signal wiring
        self.smart_view.history_added.connect(self.history_view.refresh)
        self.tools_view.send_to_calc.connect(self._send_value_to_calc)
        self.history_view.rerun_query.connect(self._rerun_from_history)

        right_col.addWidget(self.stack, stretch=1)
        outer.addLayout(right_col, stretch=1)

        self.statusBar().showMessage(tr("status_ready"))
        self._apply_theme()
        self.switch_mode(0)

    def switch_mode(self, idx: int) -> None:
        self.stack.setCurrentIndex(idx)
        for i, btn in enumerate(self._nav_buttons):
            btn.setProperty("active", i == idx)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        _icon, key, sub_key = self._nav_items[idx]
        self.mode_title_lbl.setText(tr(key))
        self.mode_sub_lbl.setText(tr(sub_key))

    def _on_angle_changed(self, mode: str) -> None:
        self.calc.angle_mode = mode  # type: ignore[assignment]
        self.smart_view._update_var_status()
        self.statusBar().showMessage(f"Açı Modu / Angle Mode: {mode}")

    def _on_fmt_changed(self, fmt: str) -> None:
        self.calc.number_format = fmt  # type: ignore[assignment]
        self.smart_view._update_var_status()
        self.statusBar().showMessage(f"Biçim / Format: {fmt}")

    def _toggle_theme(self) -> None:
        self._dark_mode = not self._dark_mode
        self._apply_theme()

    def _apply_theme(self) -> None:
        palette = set_theme(self._dark_mode)
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(build_stylesheet(palette))
        self.theme_btn.setText("☀ Light" if self._dark_mode else "🌙 Dark")
        self.smart_view.refresh_theme()

    def _toggle_language(self) -> None:
        set_lang("en" if get_lang() == "tr" else "tr")
        for idx, (icon, key, sub_key) in enumerate(self._nav_items):
            self._nav_buttons[idx].setText(f" {icon}  {tr(key).replace('&', '&&')}")
            self._nav_buttons[idx].setToolTip(f"{tr(key)} — {tr(sub_key)}")
        cur = self.stack.currentIndex()
        _icon, key, sub_key = self._nav_items[cur]
        self.mode_title_lbl.setText(tr(key))
        self.mode_sub_lbl.setText(tr(sub_key))
        self.smart_view.input_edit.setPlaceholderText(tr("smart_placeholder"))
        self.smart_view.solve_btn.setText(f"⚡ {tr('solve_btn')}")
        self.statusBar().showMessage(tr("status_ready"))

    def _send_value_to_calc(self, token: str) -> None:
        self.switch_mode(0)
        self.smart_view._insert_token(token)

    def _rerun_from_history(self, query: str) -> None:
        self.switch_mode(0)
        self.smart_view.run_query(query)

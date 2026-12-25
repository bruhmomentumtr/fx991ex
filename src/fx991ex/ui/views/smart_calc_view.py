"""Flagship Smart Calculate View: WolframAlpha Query Bar + Natural Display + Photomath Steps + ClassWiz Keypad."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ...core.calculator import ScientificCalculator
from ...core.history import HistoryManager
from ...core.parser import parse_math, safe_to_latex
from ...core.smart_solver import SmartResponse, SmartSolver
from ...i18n import tr
from ..widgets.keypad import ClassWizKeypad
from ..widgets.plot_canvas import MathPlotCanvas
from ..widgets.result_cards import MathLabel, ResultPodCard, StepByStepWidget

QUICK_EXAMPLES = [
    ("Kuadratik", "x^2 - 5x + 6 = 0"),
    ("Türev", "diff x^3 * sin(x)"),
    ("Belirli İntegral", "integrate sin(x) from 0 to pi"),
    ("Limit", "limit (sin(x))/x as x->0"),
    ("ODE", "ode y'' + 4*y = 0"),
    ("Birim", "120 km/h to m/s"),
    ("Kimya", "molar mass H2SO4"),
    ("Asal", "prime factors 2520"),
    ("Casio Trig", "sin(30) + cos(60) + sqrt(3)/2"),
]


class SmartCalcView(QWidget):
    """Main all-in-one calculator + WolframAlpha pods + Photomath steps + Casio fx-991EX keypad."""

    history_added = Signal()

    def __init__(
        self,
        calculator: ScientificCalculator,
        solver: SmartSolver,
        history: HistoryManager,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.calc = calculator
        self.solver = solver
        self.history = history
        self._last_response: SmartResponse | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        # --- Universal WolframAlpha-style Query Input Bar ---
        input_row = QHBoxLayout()
        input_row.setSpacing(8)
        self.input_edit = QLineEdit()
        self.input_edit.setObjectName("SmartInput")
        self.input_edit.setPlaceholderText(tr("smart_placeholder"))
        self.input_edit.returnPressed.connect(self.solve_current)
        self.input_edit.textChanged.connect(self._update_live_preview)
        input_row.addWidget(self.input_edit, stretch=1)

        self.solve_btn = QPushButton(f"⚡ {tr('solve_btn')}")
        self.solve_btn.setObjectName("PrimaryBtn")
        self.solve_btn.setMinimumHeight(44)
        self.solve_btn.clicked.connect(self.solve_current)
        input_row.addWidget(self.solve_btn)

        self.clear_btn = QPushButton(tr("clear_btn"))
        self.clear_btn.setMinimumHeight(44)
        self.clear_btn.clicked.connect(self.clear_all)
        input_row.addWidget(self.clear_btn)

        self.keypad_toggle_btn = QPushButton(f"⌨ {tr('keypad_toggle')}")
        self.keypad_toggle_btn.setCheckable(True)
        self.keypad_toggle_btn.setChecked(True)
        self.keypad_toggle_btn.setMinimumHeight(44)
        self.keypad_toggle_btn.clicked.connect(self._toggle_keypad)
        input_row.addWidget(self.keypad_toggle_btn)

        root.addLayout(input_row)

        # --- Natural Textbook Live Preview + Quick Example Chips ---
        preview_card = QFrame()
        preview_card.setObjectName("DisplayBox")
        pv_lay = QVBoxLayout(preview_card)
        pv_lay.setContentsMargins(14, 8, 14, 8)
        pv_lay.setSpacing(4)

        pv_head = QHBoxLayout()
        pv_lbl = QLabel(tr("natural_preview"))
        pv_lbl.setObjectName("Muted")
        pv_head.addWidget(pv_lbl)
        pv_head.addStretch()
        self.vars_lbl = QLabel("Ans = 0  |  M = 0")
        self.vars_lbl.setObjectName("Muted")
        pv_head.addWidget(self.vars_lbl)
        pv_lay.addLayout(pv_head)

        self.preview_math = MathLabel("", "f(x)", fontsize=15)
        self.preview_math.setMinimumHeight(34)
        pv_lay.addWidget(self.preview_math)
        root.addWidget(preview_card)

        # Quick chips row
        chips_row = QHBoxLayout()
        chips_row.setSpacing(6)
        chips_lbl = QLabel(f"{tr('quick_examples')}:")
        chips_lbl.setObjectName("Muted")
        chips_row.addWidget(chips_lbl)
        for label, example in QUICK_EXAMPLES:
            chip = QPushButton(label)
            chip.setObjectName("ChipBtn")
            chip.setToolTip(example)
            chip.clicked.connect(lambda _c=False, ex=example: self.run_query(ex))
            chips_row.addWidget(chip)
        chips_row.addStretch()
        root.addLayout(chips_row)

        # --- Main Split Area: Left/Top Results + Steps + Plot, Right/Bottom Casio Keypad ---
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setHandleWidth(6)

        # Scrollable Results Area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.results_container = QWidget()
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setContentsMargins(0, 0, 6, 0)
        self.results_layout.setSpacing(10)

        welcome = QLabel(tr("no_results"))
        welcome.setObjectName("Muted")
        welcome.setWordWrap(True)
        welcome.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome.setMinimumHeight(140)
        self.results_layout.addWidget(welcome)
        self.results_layout.addStretch()
        self.scroll.setWidget(self.results_container)
        self.splitter.addWidget(self.scroll)

        # Right Pane: Casio fx-991EX ClassWiz Keypad Card
        self.keypad_card = QFrame()
        self.keypad_card.setObjectName("Card")
        self.keypad_card.setMinimumWidth(340)
        self.keypad_card.setMaximumWidth(450)
        kp_lay = QVBoxLayout(self.keypad_card)
        kp_lay.setContentsMargins(12, 10, 12, 12)
        kp_lay.setSpacing(6)

        kp_header = QHBoxLayout()
        kp_title = QLabel("CASIO fx-991EX CLASSWIZ")
        kp_title.setStyleSheet("font-weight: 800; letter-spacing: 1px; font-size: 12px;")
        kp_header.addWidget(kp_title)
        kp_header.addStretch()
        kp_badge = QLabel("NATURAL-V.P.A.M.")
        kp_badge.setObjectName("Badge")
        kp_header.addWidget(kp_badge)
        kp_lay.addLayout(kp_header)

        self.keypad = ClassWizKeypad()
        self.keypad.insert_text.connect(self._insert_token)
        self.keypad.action_triggered.connect(self._on_keypad_action)
        kp_lay.addWidget(self.keypad)
        kp_lay.addStretch()

        self.splitter.addWidget(self.keypad_card)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 2)
        root.addWidget(self.splitter, stretch=1)

    def _toggle_keypad(self, checked: bool) -> None:
        self.keypad_card.setVisible(checked)

    def _insert_token(self, token: str) -> None:
        pos = self.input_edit.cursorPosition()
        cur = self.input_edit.text()
        new_text = cur[:pos] + token + cur[pos:]
        self.input_edit.setText(new_text)
        # Put cursor neatly inside () if token ends with ()
        if token == "()/()":
            self.input_edit.setCursorPosition(pos + 1)
        else:
            self.input_edit.setCursorPosition(pos + len(token))
        self.input_edit.setFocus()

    def _on_keypad_action(self, action: str) -> None:
        if action == "del":
            self.input_edit.backspace()
        elif action == "ac":
            self.clear_all()
        elif action == "eval":
            self.solve_current()
        elif action == "sd":
            self.calc.show_decimal_primary = not self.calc.show_decimal_primary
            if self.input_edit.text().strip():
                self.solve_current()
        elif action == "eng":
            self.calc.number_format = "ENG" if self.calc.number_format != "ENG" else "NORM"
            if self.input_edit.text().strip():
                self.solve_current()
        elif action == "fact":
            txt = self.input_edit.text().strip()
            if txt:
                self.run_query(f"prime factors {txt}")

    def _update_live_preview(self, text: str) -> None:
        s = text.strip()
        if not s:
            self.preview_math.set_math("", "Natural Textbook Preview")
            return
        try:
            if "=" in s and not any(op in s for op in ("<=", ">=", ":=")):
                l_s, r_s = s.split("=", 1)
                if l_s.strip() and r_s.strip():
                    l_e = parse_math(l_s, angle_mode=self.calc.angle_mode)
                    r_e = parse_math(r_s, angle_mode=self.calc.angle_mode)
                    self.preview_math.set_math(f"{safe_to_latex(l_e)} = {safe_to_latex(r_e)}", s)
                    return
            expr = parse_math(s, angle_mode=self.calc.angle_mode, variables=self.calc.variables)
            self.preview_math.set_math(safe_to_latex(expr), s)
        except Exception:
            self.preview_math.set_math("", s)

    def clear_all(self) -> None:
        self.input_edit.clear()
        self._clear_results()
        welcome = QLabel(tr("no_results"))
        welcome.setObjectName("Muted")
        welcome.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome.setMinimumHeight(140)
        self.results_layout.insertWidget(0, welcome)

    def _clear_results(self) -> None:
        while self.results_layout.count() > 1:
            item = self.results_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def run_query(self, query: str) -> None:
        self.input_edit.setText(query)
        self.solve_current()

    def solve_current(self) -> None:
        query = self.input_edit.text().strip()
        if not query:
            return
        resp = self.solver.solve_query(query)
        self._last_response = resp
        self._render_response(resp)
        self._update_var_status()

        if not resp.error:
            self.history.add(
                mode=resp.category.upper(),
                query=resp.query,
                result=resp.summary_text,
                latex=resp.pods[0].latex if resp.pods else "",
            )
            self.history_added.emit()

    def _update_var_status(self) -> None:
        ans_s = str(self.calc.variables.get("Ans", 0))
        m_s = str(self.calc.variables.get("M", 0))
        if len(ans_s) > 22:
            ans_s = ans_s[:22] + "…"
        self.vars_lbl.setText(f"Ans = {ans_s}  |  M = {m_s}  |  {self.calc.angle_mode} · {self.calc.number_format}")

    def _render_response(self, resp: SmartResponse) -> None:
        self._clear_results()
        idx = 0

        if resp.error:
            err_card = QFrame()
            err_card.setObjectName("Card")
            el = QVBoxLayout(err_card)
            t = QLabel(f"⚠ {tr('error_title')}")
            t.setStyleSheet("color: #EF4444; font-weight: 700; font-size: 14px;")
            msg = QLabel(resp.error)
            msg.setWordWrap(True)
            el.addWidget(t)
            el.addWidget(msg)
            self.results_layout.insertWidget(idx, err_card)
            return

        # Render WolframAlpha-style Result Pods
        for pod in resp.pods:
            card = ResultPodCard(pod)
            self.results_layout.insertWidget(idx, card)
            idx += 1

        # Render Photomath-style Step-by-Step Accordion
        if resp.steps:
            step_w = StepByStepWidget(resp.steps, expanded=True)
            self.results_layout.insertWidget(idx, step_w)
            idx += 1

        # Render Interactive Plot Pod if applicable
        if resp.plot_spec is not None and resp.plot_spec.expressions:
            plot_card = QFrame()
            plot_card.setObjectName("Card")
            pl = QVBoxLayout(plot_card)
            pl.setContentsMargins(10, 10, 10, 10)
            hdr = QLabel(f"📈 {tr('graph_preview')}")
            hdr.setObjectName("SectionTitle")
            pl.addWidget(hdr)
            canvas = MathPlotCanvas(show_toolbar=True, height=300)
            canvas.plot_spec(resp.plot_spec)
            pl.addWidget(canvas)
            self.results_layout.insertWidget(idx, plot_card)
            idx += 1

    def refresh_theme(self) -> None:
        if self._last_response is not None:
            self._render_response(self._last_response)
        self._update_live_preview(self.input_edit.text())

"""Flagship Smart Calculate View: 2D Natural Textbook Visual Editor + Photomath Instant Actions + ClassWiz Keypad."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QCheckBox,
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
from ...core.math_ast import MatrixNode
from ...core.smart_solver import SmartResponse, SmartSolver
from ...i18n import tr
from ..widgets.keypad import ClassWizKeypad
from ..widgets.math_editor import VisualMathEditor
from ..widgets.plot_canvas import MathPlotCanvas
from ..widgets.result_cards import ResultPodCard, StepByStepWidget

# Visual template buttons (Photomath / Casio V.P.A.M. one-click box inserters)
VISUAL_TEMPLATES: list[tuple[str, str, str]] = [
    ("a/b", "frac", "Kesir (Pay / Payda kutuları — / tuşu)"),
    ("√□", "sqrt", "Karekök"),
    ("ⁿ√□", "nroot", "n. Dereceden Kök"),
    ("x²", "sq", "Karesi"),
    ("x^□", "pow", "Üs / Kuvvet (^ tuşu)"),
    ("log□(□)", "log_base", "Tabanlı Logaritma"),
    ("|□|", "abs", "Mutlak Değer"),
    ("d/dx", "deriv", "Türev Şablonu"),
    ("∫ₐᵇ", "int_def", "Belirli İntegral Şablonu"),
    ("∫ dx", "int_indef", "Belirsiz İntegral Şablonu"),
    ("lim", "limit", "Limit Şablonu"),
    ("∑", "sum", "Toplam Sembolü"),
    ("∏", "prod", "Çarpım Sembolü"),
    ("[2×2]", "mat2", "2×2 Matris Kutusu"),
    ("[3×3]", "mat3", "3×3 Matris Kutusu"),
]

# Visual Quick Examples loaded directly as editable 2D textbook boxes!
VISUAL_EXAMPLES: list[tuple[str, str, str]] = [
    ("Kuadratik", "latex", r"x^{2} - 5x + 6 = 0"),
    ("Kesirli Denklem", "latex", r"\frac{x^{2}-1}{x-1} = 5"),
    ("Türev", "latex", r"\frac{d}{dx}\left(x^{3}\cdot\sin(x)\right)"),
    ("Belirli İntegral", "latex", r"\int_{0}^{\pi} \sin(x)\,dx"),
    ("Limit", "latex", r"\lim_{x \to 0} \frac{\sin(x)}{x}"),
    ("Toplam ∑", "latex", r"\sum_{k=1}^{100} k^{2}"),
    ("Matris 2×2", "latex", r"\begin{bmatrix} 2 & 1 \\ 1 & 3 \end{bmatrix}"),
    ("Casio Trig", "latex", r"\sin(30) + \frac{\sqrt{3}}{2}"),
    ("Birim", "text", "120 km/h to m/s"),
    ("Kimya", "text", "molar mass H2SO4"),
]


class SmartCalcView(QWidget):
    """Casio Natural-V.P.A.M. 2D Visual Math Editor + Photomath Instant Solver + WolframAlpha Pods."""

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
        self._syncing_latex = False

        # Debounce timer for Photomath-style live auto-solve as user fills visual boxes
        self._auto_timer = QTimer(self)
        self._auto_timer.setSingleShot(True)
        self._auto_timer.setInterval(480)
        self._auto_timer.timeout.connect(self._auto_solve_if_ready)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(8)

        # --- HERO: 2D Natural Textbook Visual Editor (Click any □ box and type!) ---
        editor_header = QHBoxLayout()
        ed_title = QLabel("📘 Doğal Kitap Ekranı (Tıkla, Kutucukları Doldur — Otomatik Çöz)")
        ed_title.setStyleSheet("font-weight: 700; font-size: 13px;")
        editor_header.addWidget(ed_title)
        editor_header.addStretch()

        self.vars_lbl = QLabel("Ans = 0  |  M = 0  |  DEG · NORM")
        self.vars_lbl.setObjectName("Muted")
        editor_header.addWidget(self.vars_lbl)

        self.auto_solve_chk = QCheckBox("Canlı Çöz")
        self.auto_solve_chk.setChecked(True)
        self.auto_solve_chk.setToolTip("Kutucukları doldurur doldurmaz otomatik çöz (Photomath modu)")
        editor_header.addWidget(self.auto_solve_chk)

        self.latex_toggle_btn = QPushButton("LaTeX / Metin")
        self.latex_toggle_btn.setObjectName("SmallBtn")
        self.latex_toggle_btn.setCheckable(True)
        self.latex_toggle_btn.setChecked(True)
        self.latex_toggle_btn.clicked.connect(self._toggle_latex_bar)
        editor_header.addWidget(self.latex_toggle_btn)

        self.keypad_toggle_btn = QPushButton(f"⌨ {tr('keypad_toggle')}")
        self.keypad_toggle_btn.setObjectName("SmallBtn")
        self.keypad_toggle_btn.setCheckable(True)
        self.keypad_toggle_btn.setChecked(True)
        self.keypad_toggle_btn.clicked.connect(self._toggle_keypad)
        editor_header.addWidget(self.keypad_toggle_btn)
        root.addLayout(editor_header)

        # Main 2D visual math canvas + primary Solve/Clear buttons
        hero_row = QHBoxLayout()
        hero_row.setSpacing(8)

        self.editor = VisualMathEditor()
        self.editor.changed.connect(self._on_visual_changed)
        self.editor.submitted.connect(self.solve_current)
        hero_row.addWidget(self.editor, stretch=1)

        btn_col = QVBoxLayout()
        btn_col.setSpacing(6)
        self.solve_btn = QPushButton(f"⚡ {tr('solve_btn')}")
        self.solve_btn.setObjectName("PrimaryBtn")
        self.solve_btn.setMinimumHeight(48)
        self.solve_btn.setMinimumWidth(128)
        self.solve_btn.clicked.connect(self.solve_current)
        btn_col.addWidget(self.solve_btn)

        self.clear_btn = QPushButton(tr("clear_btn"))
        self.clear_btn.setMinimumHeight(38)
        self.clear_btn.clicked.connect(self.clear_all)
        btn_col.addWidget(self.clear_btn)
        hero_row.addLayout(btn_col)
        root.addLayout(hero_row)

        # --- Photomath-style One-Click 2D Visual Template Ribbon ---
        tpl_row = QHBoxLayout()
        tpl_row.setSpacing(5)
        for label, kind, tip in VISUAL_TEMPLATES:
            b = QPushButton(label)
            b.setObjectName("KeyFn")
            b.setToolTip(tip)
            b.setMinimumHeight(30)
            b.clicked.connect(lambda _c=False, k=kind: self.editor.insert_template(k))
            tpl_row.addWidget(b)
        root.addLayout(tpl_row)

        # --- Synced LaTeX & Wolfram Text Bar (paste LaTeX or type natural queries like '120 km/h to m/s') ---
        self.latex_bar = QWidget()
        lb_lay = QHBoxLayout(self.latex_bar)
        lb_lay.setContentsMargins(0, 0, 0, 0)
        lb_lay.setSpacing(6)
        lb_lbl = QLabel("LaTeX / Wolfram:")
        lb_lbl.setObjectName("Muted")
        lb_lay.addWidget(lb_lbl)

        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText(
            r"LaTeX yapıştır (\frac{x^2-1}{x-1}) veya Wolfram sorgusu yaz (120 km/h to m/s, molar mass H2SO4, ode y''+4y=0)"
        )
        self.input_edit.returnPressed.connect(self._apply_latex_bar_and_solve)
        lb_lay.addWidget(self.input_edit, stretch=1)

        to_vis_btn = QPushButton("↩ Görsele Aktar")
        to_vis_btn.setObjectName("SmallBtn")
        to_vis_btn.setToolTip("LaTeX ifadesini yukarıdaki düzenlenebilir 2D kutucuklara çevir")
        to_vis_btn.clicked.connect(self._import_latex_to_visual)
        lb_lay.addWidget(to_vis_btn)
        root.addWidget(self.latex_bar)

        # --- Dynamic Photomath Action Pills ("Ne Yapalım?") + Visual Quick Examples ---
        self.action_pills_bar = QWidget()
        self.action_pills_lay = QHBoxLayout(self.action_pills_bar)
        self.action_pills_lay.setContentsMargins(0, 0, 0, 0)
        self.action_pills_lay.setSpacing(6)
        self.action_pills_bar.setVisible(False)
        root.addWidget(self.action_pills_bar)

        chips_row = QHBoxLayout()
        chips_row.setSpacing(5)
        chips_lbl = QLabel(f"{tr('quick_examples')}:")
        chips_lbl.setObjectName("Muted")
        chips_row.addWidget(chips_lbl)
        for label, mode, payload in VISUAL_EXAMPLES:
            chip = QPushButton(label)
            chip.setObjectName("ChipBtn")
            chip.setToolTip(payload)
            chip.clicked.connect(lambda _c=False, m=mode, p=payload: self._load_example(m, p))
            chips_row.addWidget(chip)
        chips_row.addStretch()
        root.addLayout(chips_row)

        # --- Main Split Area: Left Results/Steps/Graph, Right Casio fx-991EX ClassWiz Keypad ---
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setHandleWidth(6)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.results_container = QWidget()
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setContentsMargins(0, 0, 6, 0)
        self.results_layout.setSpacing(10)

        welcome = QLabel(
            "Yukarıdaki kitap ekranına tıklayıp doğrudan yazabilir, şablonlardan (a/b, √□, ∫ₐᵇ, d/dx, lim, ∑, [2×2]) "
            "birini seçip kutucukları doldurabilir veya Hızlı Örnekler'e tıklayarak anında adım adım çözüm görebilirsiniz."
        )
        welcome.setObjectName("Muted")
        welcome.setWordWrap(True)
        welcome.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome.setMinimumHeight(140)
        self.results_layout.addWidget(welcome)
        self.results_layout.addStretch()
        self.scroll.setWidget(self.results_container)
        self.splitter.addWidget(self.scroll)

        # Right Pane: Casio fx-991EX ClassWiz Keypad with D-Pad
        self.keypad_card = QFrame()
        self.keypad_card.setObjectName("Card")
        self.keypad_card.setMinimumWidth(345)
        self.keypad_card.setMaximumWidth(440)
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
        self.keypad.insert_char.connect(self.editor.insert_char)
        self.keypad.template_triggered.connect(self.editor.insert_template)
        self.keypad.nav_triggered.connect(self.editor.navigate)
        self.keypad.action_triggered.connect(self._on_keypad_action)
        kp_lay.addWidget(self.keypad)
        kp_lay.addStretch()

        self.splitter.addWidget(self.keypad_card)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 2)
        root.addWidget(self.splitter, stretch=1)

    def _toggle_keypad(self, checked: bool) -> None:
        self.keypad_card.setVisible(checked)

    def _toggle_latex_bar(self, checked: bool) -> None:
        self.latex_bar.setVisible(checked)

    def _on_visual_changed(self) -> None:
        if not self._syncing_latex:
            self._syncing_latex = True
            self.input_edit.setText(self.editor.to_latex())
            self._syncing_latex = False
        self._refresh_photomath_actions()
        if self.auto_solve_chk.isChecked():
            self._auto_timer.start()

    def _auto_solve_if_ready(self) -> None:
        if self.editor.doc.is_empty():
            return
        if self.editor.doc.has_incomplete_boxes():
            return
        query = self.editor.to_query().strip()
        if not query:
            return
        # Silent auto-solve: ignore partial syntax errors while still typing
        resp = self.solver.solve_query(query)
        if not resp.error:
            self._last_response = resp
            self._render_response(resp)
            self._update_var_status()

    def _refresh_photomath_actions(self) -> None:
        """Show contextual Photomath-style one-click action pills for the current visual expression."""
        while self.action_pills_lay.count():
            it = self.action_pills_lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()

        if self.editor.doc.is_empty() or self.editor.doc.has_incomplete_boxes():
            self.action_pills_bar.setVisible(False)
            return

        expr = self.editor.to_query().strip()
        pills: list[tuple[str, str]] = []

        if len(self.editor.doc.root.items) == 1 and isinstance(self.editor.doc.root.items[0], MatrixNode):
            mat_expr = self.editor.doc.root.items[0].to_expr()
            pills = [
                ("Determinant", f"det {mat_expr}"),
                ("Ters (A⁻¹)", f"inv {mat_expr}"),
                ("RREF", f"rref {mat_expr}"),
                ("Özdeğerler", f"eigen {mat_expr}"),
                ("Transpoz", f"transpose {mat_expr}"),
            ]
        elif (
            "x" in expr
            and "=" not in expr
            and not any(expr.startswith(p) for p in ("diff", "d/d", "integrate", "limit", "sum", "prod"))
        ):
            pills = [
                ("Çöz (= 0)", f"{expr} = 0"),
                ("Çarpanlara Ayır", f"factor {expr}"),
                ("Aç (Expand)", f"expand {expr}"),
                ("Türev Al (d/dx)", f"diff {expr}"),
                ("İntegral Al (∫)", f"integrate {expr}"),
                ("Sadeleştir", f"simplify {expr}"),
                ("Grafik Çiz", f"plot {expr}"),
            ]
        elif expr.isdigit() and len(expr) <= 12:
            pills = [
                ("Asal Çarpanlar (FACT)", f"prime factors {expr}"),
                ("Asal mı?", f"isprime {expr}"),
            ]

        if not pills:
            self.action_pills_bar.setVisible(False)
            return

        lbl = QLabel("✦ Ne yapalım?:")
        lbl.setStyleSheet("color: #10B981; font-weight: 700; font-size: 12px;")
        self.action_pills_lay.addWidget(lbl)
        for text, cmd in pills:
            btn = QPushButton(text)
            btn.setObjectName("SmallBtn")
            btn.clicked.connect(lambda _c=False, q=cmd: self._execute_solver_query(q, record_history=True))
            self.action_pills_lay.addWidget(btn)
        self.action_pills_lay.addStretch()
        self.action_pills_bar.setVisible(True)

    def _load_example(self, mode: str, payload: str) -> None:
        if mode == "latex":
            self.editor.set_from_latex(payload)
            self.solve_current()
        else:
            self.run_query(payload)

    def _import_latex_to_visual(self) -> None:
        txt = self.input_edit.text().strip()
        if txt:
            self.editor.set_from_latex(txt)
            self.editor.setFocus()

    def _apply_latex_bar_and_solve(self) -> None:
        txt = self.input_edit.text().strip()
        if not txt:
            return
        # Natural-language / command queries go straight to Wolfram SmartSolver; math/LaTeX loads visually too
        lower = txt.lower()
        is_text_cmd = any(
            lower.startswith(k)
            for k in (
                "molar",
                "mol ",
                "chem",
                "kimya",
                "ode",
                "dsolve",
                "laplace",
                "ilaplace",
                "plot",
                "grafik",
                "prime",
                "isprime",
                "factor ",
                "expand ",
                "simplify ",
                "det ",
                "inv ",
                "rref ",
                "eigen",
                "solve ",
                "türev",
                "diff ",
                "integrate ",
                "limit ",
                "taylor ",
                "sum ",
            )
        ) or (" to " in lower or " in " in lower)

        if is_text_cmd:
            self._execute_solver_query(txt, record_history=True)
        else:
            self.editor.set_from_latex(txt)
            self.solve_current()

    def _on_keypad_action(self, action: str) -> None:
        if action == "del":
            self.editor.navigate("backspace")
        elif action == "tab":
            self.editor.navigate("tab")
        elif action == "ac":
            self.clear_all()
        elif action == "eval":
            self.solve_current()
        elif action == "sd":
            self.calc.show_decimal_primary = not self.calc.show_decimal_primary
            self.solve_current()
        elif action == "eng":
            self.calc.number_format = "ENG" if self.calc.number_format != "ENG" else "NORM"
            self.solve_current()
        elif action == "fact":
            q = self.editor.to_query().strip() or self.input_edit.text().strip()
            if q:
                self._execute_solver_query(f"prime factors {q}", record_history=True)

    def clear_all(self) -> None:
        self._auto_timer.stop()
        self.editor.clear()
        self.input_edit.clear()
        self.action_pills_bar.setVisible(False)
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
                w.hide()
                w.setParent(None)
                w.deleteLater()

    def _insert_token(self, token: str) -> None:
        """Called when sending a constant value from ToolsView into the calculator."""
        self.editor.insert_template(f"text:{token}")

    def run_query(self, query: str) -> None:
        """Run a text or LaTeX query (from History, tests, or Quick Examples)."""
        self.input_edit.setText(query)
        self._apply_latex_bar_and_solve()

    def solve_current(self) -> None:
        self._auto_timer.stop()
        if not self.editor.doc.is_empty():
            query = self.editor.to_query().strip()
        else:
            query = self.input_edit.text().strip()
        if not query:
            return
        self._execute_solver_query(query, record_history=True)

    def _execute_solver_query(self, query: str, record_history: bool = True) -> None:
        resp = self.solver.solve_query(query)
        self._last_response = resp
        self._render_response(resp)
        self._update_var_status()

        if record_history and not resp.error:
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
        if len(ans_s) > 18:
            ans_s = ans_s[:18] + "…"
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

        for pod in resp.pods:
            card = ResultPodCard(pod)
            self.results_layout.insertWidget(idx, card)
            idx += 1

        if resp.steps:
            step_w = StepByStepWidget(resp.steps, expanded=True)
            self.results_layout.insertWidget(idx, step_w)
            idx += 1

        if resp.plot_spec is not None and resp.plot_spec.expressions:
            plot_card = QFrame()
            plot_card.setObjectName("Card")
            pl = QVBoxLayout(plot_card)
            pl.setContentsMargins(10, 10, 10, 10)
            hdr = QLabel(f"📈 {tr('graph_preview')}")
            hdr.setObjectName("SectionTitle")
            pl.addWidget(hdr)
            canvas = MathPlotCanvas(show_toolbar=True, height=290)
            canvas.plot_spec(resp.plot_spec)
            pl.addWidget(canvas)
            self.results_layout.insertWidget(idx, plot_card)
            idx += 1

    def refresh_theme(self) -> None:
        self.editor.update()
        if self._last_response is not None:
            self._render_response(self._last_response)

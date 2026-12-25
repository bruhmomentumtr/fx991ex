"""Equation, Polynomial, Simultaneous Linear System, Inequality & ODE Solver View."""

from __future__ import annotations

from fx991ex.ui.qt_compat import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ...core.equations import (
    solve_linear_system_matrix,
    solve_numeric,
    solve_ode,
    solve_polynomial,
    steps_for_inequality,
)
from ...core.parser import safe_to_latex, try_float
from ...core.smart_solver import PlotSpec, ResultPod
from ...i18n import tr
from ..widgets.plot_canvas import MathPlotCanvas
from ..widgets.result_cards import ResultPodCard, StepByStepWidget


class EquationView(QWidget):
    """Dedicated Casio fx-991EX Equation/Func Mode + Inequalities + ODE Solver."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        tabs = QTabWidget()
        tabs.addTab(self._build_poly_tab(), "Polinom (axⁿ+…=0)")
        tabs.addTab(self._build_system_tab(), "Lineer Sistem (Ax=b)")
        tabs.addTab(self._build_ineq_ode_tab(), "Eşitsizlik && ODE && Sayısal")
        root.addWidget(tabs)

    def _make_result_scroll(self) -> tuple[QScrollArea, QVBoxLayout]:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        cont = QWidget()
        lay = QVBoxLayout(cont)
        lay.setContentsMargins(0, 4, 4, 4)
        lay.setSpacing(8)
        lay.addStretch()
        scroll.setWidget(cont)
        return scroll, lay

    @staticmethod
    def _clear_lay(lay: QVBoxLayout) -> None:
        while lay.count() > 1:
            it = lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()

    # --- Tab 1: Polynomial Solver (Degree 2..6) ---
    def _build_poly_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(10)

        top = QHBoxLayout()
        top.addWidget(QLabel("Derece (Degree):"))
        self.poly_deg = QSpinBox()
        self.poly_deg.setRange(1, 6)
        self.poly_deg.setValue(2)
        self.poly_deg.valueChanged.connect(self._rebuild_poly_inputs)
        top.addWidget(self.poly_deg)

        btn = QPushButton(f"⚡ {tr('solve_btn')}")
        btn.setObjectName("PrimaryBtn")
        btn.clicked.connect(self._solve_poly)
        top.addWidget(btn)
        top.addStretch()
        lay.addLayout(top)

        self.poly_inputs_row = QHBoxLayout()
        self.poly_edits: list[QLineEdit] = []
        lay.addLayout(self.poly_inputs_row)

        self.poly_scroll, self.poly_res_lay = self._make_result_scroll()
        lay.addWidget(self.poly_scroll, stretch=1)

        self._rebuild_poly_inputs(2)
        return w

    def _rebuild_poly_inputs(self, deg: int) -> None:
        while self.poly_inputs_row.count():
            it = self.poly_inputs_row.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()
        self.poly_edits = []
        defaults = {2: ["1", "-5", "6"], 3: ["1", "-6", "11", "-6"]}.get(deg, ["1"] + ["0"] * deg)
        for i in range(deg + 1):
            power = deg - i
            ed = QLineEdit(defaults[i] if i < len(defaults) else "0")
            ed.setFixedWidth(72)
            self.poly_edits.append(ed)
            self.poly_inputs_row.addWidget(ed)
            lbl = QLabel(f"x^{power} +" if power > 1 else ("x +" if power == 1 else "= 0"))
            lbl.setStyleSheet("font-weight: 700;")
            self.poly_inputs_row.addWidget(lbl)
        self.poly_inputs_row.addStretch()

    def _solve_poly(self) -> None:
        self._clear_lay(self.poly_res_lay)
        try:
            coeffs = [ed.text().strip() or "0" for ed in self.poly_edits]
            sol = solve_polynomial(coeffs)
            idx = 0
            roots_tex = ",\\quad ".join(f"x_{{{i+1}}} = {safe_to_latex(r)}" for i, r in enumerate(sol.roots))
            self.poly_res_lay.insertWidget(
                idx,
                ResultPodCard(
                    ResultPod(
                        title="Kökler / Roots",
                        latex=roots_tex,
                        plain="  |  ".join(f"x{i+1} ≈ {rn}" for i, rn in enumerate(sol.roots_numeric)),
                        highlight=True,
                        badge=f"deg {sol.degree}",
                    )
                ),
            )
            idx += 1

            info_parts = [f"Factored: {sol.factored}"]
            if sol.discriminant is not None:
                info_parts.append(f"Δ = {sol.discriminant}")
            for ex, ey, kind in sol.extrema:
                info_parts.append(f"{kind.upper()} @ ({ex}, {ey})")
            self.poly_res_lay.insertWidget(
                idx,
                ResultPodCard(ResultPod("Özellikler / Extrema & Discriminant", plain="   •   ".join(info_parts))),
            )
            idx += 1

            if sol.steps:
                self.poly_res_lay.insertWidget(idx, StepByStepWidget(sol.steps, expanded=True))
                idx += 1

            real_roots = [v for r in sol.roots if (v := try_float(r)) is not None]
            lo = min(real_roots) - 4 if real_roots else -8.0
            hi = max(real_roots) + 4 if real_roots else 8.0
            canvas = MathPlotCanvas(show_toolbar=True, height=270)
            canvas.plot_spec(PlotSpec(expressions=[(sol.poly_expr, f"P(x) = {sol.poly_expr}")], x_range=(lo, hi), roots=real_roots))
            self.poly_res_lay.insertWidget(idx, canvas)
        except Exception as exc:
            self.poly_res_lay.insertWidget(0, ResultPodCard(ResultPod("Error", plain=str(exc))))

    # --- Tab 2: Simultaneous Linear System (2..6 unknowns) ---
    def _build_system_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(10)

        top = QHBoxLayout()
        top.addWidget(QLabel("Bilinmeyen Sayısı (Unknowns):"))
        self.sys_n = QSpinBox()
        self.sys_n.setRange(2, 6)
        self.sys_n.setValue(3)
        self.sys_n.valueChanged.connect(self._rebuild_sys_table)
        top.addWidget(self.sys_n)

        btn = QPushButton(f"⚡ {tr('solve_btn')}")
        btn.setObjectName("PrimaryBtn")
        btn.clicked.connect(self._solve_system)
        top.addWidget(btn)
        top.addStretch()
        lay.addLayout(top)

        self.sys_table = QTableWidget()
        self.sys_table.setMaximumHeight(200)
        lay.addWidget(self.sys_table)

        self.sys_scroll, self.sys_res_lay = self._make_result_scroll()
        lay.addWidget(self.sys_scroll, stretch=1)

        self._rebuild_sys_table(3)
        return w

    def _rebuild_sys_table(self, n: int) -> None:
        names = ["x", "y", "z", "w", "u", "v"][:n]
        self.sys_table.setRowCount(n)
        self.sys_table.setColumnCount(n + 1)
        self.sys_table.setHorizontalHeaderLabels(names + ["= b"])
        sample = [
            ["2", "1", "-1", "8"],
            ["-3", "-1", "2", "-11"],
            ["-2", "1", "2", "-3"],
        ]
        for r in range(n):
            for c in range(n + 1):
                val = sample[r][c] if (n == 3 and r < 3 and c < 4) else ("1" if r == c else "0")
                self.sys_table.setItem(r, c, QTableWidgetItem(val))

    def _solve_system(self) -> None:
        self._clear_lay(self.sys_res_lay)
        try:
            n = self.sys_n.value()
            A_rows = []
            b_vals = []
            for r in range(n):
                row = []
                for c in range(n):
                    it = self.sys_table.item(r, c)
                    row.append(it.text().strip() if it and it.text().strip() else "0")
                A_rows.append(row)
                bit = self.sys_table.item(r, n)
                b_vals.append(bit.text().strip() if bit and bit.text().strip() else "0")

            sol = solve_linear_system_matrix(A_rows, b_vals)
            if sol.status == "none":
                pod = ResultPod("Çözüm / Solution", latex="\\varnothing", plain="No solution (Inconsistent)", highlight=True)
            else:
                tex = ",\\quad ".join(f"{k} = {safe_to_latex(v)}" for k, v in sol.solution_map.items())
                pln = "  |  ".join(f"{k} = {v}" for k, v in sol.solution_map.items())
                pod = ResultPod("Çözüm / Solution", latex=tex, plain=pln, highlight=True, badge=sol.status.upper())

            self.sys_res_lay.insertWidget(0, ResultPodCard(pod))
            self.sys_res_lay.insertWidget(1, StepByStepWidget(sol.steps, expanded=True))
        except Exception as exc:
            self.sys_res_lay.insertWidget(0, ResultPodCard(ResultPod("Error", plain=str(exc))))

    # --- Tab 3: Inequality, ODE & Casio SHIFT+SOLVE Numeric ---
    def _build_ineq_ode_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(10)

        # Inequality row
        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Eşitsizlik (Inequality):"))
        self.ineq_edit = QLineEdit("x^2 - 5x + 6 <= 0")
        r1.addWidget(self.ineq_edit, stretch=1)
        b1 = QPushButton("Çöz / Solve")
        b1.setObjectName("PrimaryBtn")
        b1.clicked.connect(self._solve_ineq)
        r1.addWidget(b1)
        lay.addLayout(r1)

        # ODE row
        r2 = QHBoxLayout()
        r2.addWidget(QLabel("Diferansiyel Denklem (ODE):"))
        self.ode_edit = QLineEdit("y'' + 4*y = 0")
        r2.addWidget(self.ode_edit, stretch=1)
        b2 = QPushButton("ODE Çöz")
        b2.setObjectName("EmeraldBtn")
        b2.clicked.connect(self._solve_ode)
        r2.addWidget(b2)
        lay.addLayout(r2)

        # Numeric SHIFT+SOLVE row
        r3 = QHBoxLayout()
        r3.addWidget(QLabel("Sayısal SOLVE (Newton):"))
        self.num_edit = QLineEdit("cos(x) - x = 0")
        r3.addWidget(self.num_edit, stretch=1)
        r3.addWidget(QLabel("x₀:"))
        self.num_guess = QLineEdit("0.5")
        self.num_guess.setFixedWidth(70)
        r3.addWidget(self.num_guess)
        b3 = QPushButton("SHIFT+SOLVE")
        b3.clicked.connect(self._solve_num)
        r3.addWidget(b3)
        lay.addLayout(r3)

        self.extra_scroll, self.extra_res_lay = self._make_result_scroll()
        lay.addWidget(self.extra_scroll, stretch=1)
        return w

    def _solve_ineq(self) -> None:
        self._clear_lay(self.extra_res_lay)
        try:
            sol_set, steps = steps_for_inequality(self.ineq_edit.text())
            self.extra_res_lay.insertWidget(
                0,
                ResultPodCard(ResultPod("Çözüm Kümesi", latex=safe_to_latex(sol_set), plain=str(sol_set), highlight=True)),
            )
            self.extra_res_lay.insertWidget(1, StepByStepWidget(steps, expanded=True))
        except Exception as exc:
            self.extra_res_lay.insertWidget(0, ResultPodCard(ResultPod("Error", plain=str(exc))))

    def _solve_ode(self) -> None:
        self._clear_lay(self.extra_res_lay)
        try:
            sol, steps = solve_ode(self.ode_edit.text())
            self.extra_res_lay.insertWidget(
                0,
                ResultPodCard(ResultPod("ODE Genel Çözüm", latex=safe_to_latex(sol), plain=str(sol), highlight=True, badge="ODE")),
            )
            self.extra_res_lay.insertWidget(1, StepByStepWidget(steps, expanded=True))
        except Exception as exc:
            self.extra_res_lay.insertWidget(0, ResultPodCard(ResultPod("Error", plain=str(exc))))

    def _solve_num(self) -> None:
        self._clear_lay(self.extra_res_lay)
        try:
            guess = float(self.num_guess.text().strip() or "1.0")
            root, steps = solve_numeric(self.num_edit.text(), "x", guess)
            self.extra_res_lay.insertWidget(
                0,
                ResultPodCard(ResultPod("Sayısal Kök (Newton-Raphson)", latex=f"x \\approx {root:.10g}", plain=f"x ≈ {root:.10g}", highlight=True, badge="NSOLVE")),
            )
            self.extra_res_lay.insertWidget(1, StepByStepWidget(steps, expanded=True))
        except Exception as exc:
            self.extra_res_lay.insertWidget(0, ResultPodCard(ResultPod("Error", plain=str(exc))))

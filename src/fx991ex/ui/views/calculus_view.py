"""Calculus & Analysis Studio View: Derivatives, Integrals, Limits, Series, Sums, Laplace."""

from __future__ import annotations

import sympy as sp

from fx991ex.ui.qt_compat import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ...core.calculus import (
    CalculusResult,
    compute_derivative,
    compute_integral,
    compute_laplace,
    compute_limit,
    compute_partial_fractions,
    compute_summation_or_product,
    compute_taylor_series,
)
from ...core.smart_solver import PlotSpec, ResultPod
from ...i18n import tr
from ..widgets.plot_canvas import MathPlotCanvas
from ..widgets.result_cards import ResultPodCard, StepByStepWidget


class CalculusView(QWidget):
    """Unified Calculus workbench with Photomath steps & automatic shaded plots."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        # Operation selector + Expression bar
        row1 = QHBoxLayout()
        row1.setSpacing(8)
        self.op_combo = QComboBox()
        self.op_combo.addItems(
            [
                "Türev (d/dx)",
                "Belirsiz İntegral (∫ dx)",
                "Belirli İntegral (∫ₐᵇ dx)",
                "Limit (lim x→a)",
                "Taylor / Maclaurin Serisi",
                "Toplam (∑)",
                "Çarpım (∏)",
                "Laplace Dönüşümü L{f(t)}",
                "Ters Laplace L⁻¹{F(s)}",
                "Basit Kesirler (Partial Fractions)",
            ]
        )
        self.op_combo.currentIndexChanged.connect(self._on_op_changed)
        row1.addWidget(self.op_combo)

        self.expr_edit = QLineEdit("x^3 * sin(x)")
        self.expr_edit.setObjectName("SmartInput")
        self.expr_edit.returnPressed.connect(self._compute)
        row1.addWidget(self.expr_edit, stretch=1)

        btn = QPushButton(f"⚡ {tr('compute')}")
        btn.setObjectName("PrimaryBtn")
        btn.setMinimumHeight(42)
        btn.clicked.connect(self._compute)
        row1.addWidget(btn)
        root.addLayout(row1)

        # Parameter bar
        param_row = QHBoxLayout()
        param_row.setSpacing(8)
        param_row.addWidget(QLabel("Değişken (Var):"))
        self.var_edit = QLineEdit("x")
        self.var_edit.setFixedWidth(48)
        param_row.addWidget(self.var_edit)

        self.lbl_a = QLabel("Alt Sınır / Nokta (a):")
        self.param_a = QLineEdit("0")
        self.param_a.setFixedWidth(90)
        param_row.addWidget(self.lbl_a)
        param_row.addWidget(self.param_a)

        self.lbl_b = QLabel("Üst Sınır (b):")
        self.param_b = QLineEdit("pi")
        self.param_b.setFixedWidth(90)
        param_row.addWidget(self.lbl_b)
        param_row.addWidget(self.param_b)

        self.lbl_ord = QLabel("Mertebe (Order):")
        self.order_spin = QSpinBox()
        self.order_spin.setRange(1, 12)
        self.order_spin.setValue(1)
        param_row.addWidget(self.lbl_ord)
        param_row.addWidget(self.order_spin)

        self.dir_combo = QComboBox()
        self.dir_combo.addItems(["+-", "+", "-"])
        param_row.addWidget(self.dir_combo)
        param_row.addStretch()
        root.addLayout(param_row)

        # Results scroll area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        cont = QWidget()
        self.res_lay = QVBoxLayout(cont)
        self.res_lay.setContentsMargins(0, 4, 4, 4)
        self.res_lay.setSpacing(10)
        self.res_lay.addStretch()
        self.scroll.setWidget(cont)
        root.addWidget(self.scroll, stretch=1)

        self._on_op_changed(0)

    def _on_op_changed(self, idx: int) -> None:
        # Show only relevant parameter widgets and helpful sample expressions
        samples = {
            0: ("x^3 * sin(x)", "x", "", "", 1),
            1: ("x * exp(x)", "x", "", "", 1),
            2: ("sin(x)", "x", "0", "pi", 1),
            3: ("sin(x)/x", "x", "0", "", 1),
            4: ("cos(x)", "x", "0", "", 6),
            5: ("k^2", "k", "1", "100", 1),
            6: ("k", "k", "1", "6", 1),
            7: ("exp(-2*t)*sin(3*t)", "t", "", "", 1),
            8: ("1/(s^2 + 9)", "s", "", "", 1),
            9: ("(2x + 3)/(x^2 - 1)", "x", "", "", 1),
        }
        expr, var, a, b, ord_v = samples[idx]
        self.expr_edit.setText(expr)
        self.var_edit.setText(var)
        self.param_a.setText(a)
        self.param_b.setText(b)
        self.order_spin.setValue(ord_v)

        show_a = idx in (0, 2, 3, 4, 5, 6)
        show_b = idx in (2, 5, 6)
        show_ord = idx in (0, 4)
        show_dir = idx == 3

        self.lbl_a.setVisible(show_a)
        self.param_a.setVisible(show_a)
        self.lbl_b.setVisible(show_b)
        self.param_b.setVisible(show_b)
        self.lbl_ord.setVisible(show_ord)
        self.order_spin.setVisible(show_ord)
        self.dir_combo.setVisible(show_dir)
        self.lbl_a.setText("Değer (x₀, opsiyonel):" if idx == 0 else ("Nokta (a):" if idx in (3, 4) else "Alt Sınır (a):"))

    def _clear_results(self) -> None:
        while self.res_lay.count() > 1:
            it = self.res_lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()

    def _compute(self) -> None:
        self._clear_results()
        idx = self.op_combo.currentIndex()
        expr_s = self.expr_edit.text().strip()
        var_s = self.var_edit.text().strip() or "x"
        a_s = self.param_a.text().strip()
        b_s = self.param_b.text().strip()
        order = self.order_spin.value()

        try:
            res: CalculusResult
            if idx == 0:
                res = compute_derivative(expr_s, var_s, order=order, eval_at=a_s or None)
            elif idx == 1:
                res = compute_integral(expr_s, var_s)
            elif idx == 2:
                res = compute_integral(expr_s, var_s, lower_str=a_s or "0", upper_str=b_s or "1")
            elif idx == 3:
                res = compute_limit(expr_s, var_s, point_str=a_s or "0", direction=self.dir_combo.currentText())
            elif idx == 4:
                res = compute_taylor_series(expr_s, var_s, around_str=a_s or "0", order=max(2, order))
            elif idx == 5:
                res = compute_summation_or_product(expr_s, var_s, a_s or "1", b_s or "10", is_product=False)
            elif idx == 6:
                res = compute_summation_or_product(expr_s, var_s, a_s or "1", b_s or "6", is_product=True)
            elif idx == 7:
                res = compute_laplace(expr_s, inverse=False)
            elif idx == 8:
                res = compute_laplace(expr_s, inverse=True)
            else:
                res = compute_partial_fractions(expr_s, var_s)

            pos = 0
            self.res_lay.insertWidget(
                pos,
                ResultPodCard(
                    ResultPod(
                        title=self.op_combo.currentText(),
                        latex=res.exact_latex,
                        plain=str(res.exact),
                        highlight=True,
                        badge=res.operation.upper(),
                    )
                ),
            )
            pos += 1
            if res.decimal_str:
                self.res_lay.insertWidget(
                    pos,
                    ResultPodCard(ResultPod(tr("decimal_approx"), latex=res.decimal_str, plain=res.decimal_str)),
                )
                pos += 1
            if res.steps:
                self.res_lay.insertWidget(pos, StepByStepWidget(res.steps, expanded=True))
                pos += 1
            if res.plot_expr is not None and len(res.plot_expr.free_symbols) <= 1:
                exprs = [(res.plot_expr, f"f({var_s})")]
                if res.plot_secondary is not None:
                    exprs.append((res.plot_secondary, "Result"))
                x_rng = (-6.0, 6.0)
                if res.shade_bounds:
                    lo, hi = res.shade_bounds
                    pad = max(1.0, (hi - lo) * 0.4)
                    x_rng = (lo - pad, hi + pad)
                canvas = MathPlotCanvas(show_toolbar=True, height=290)
                canvas.plot_spec(PlotSpec(expressions=exprs, var=sp.Symbol(var_s), x_range=x_rng, shade_bounds=res.shade_bounds))
                self.res_lay.insertWidget(pos, canvas)
        except Exception as exc:
            self.res_lay.insertWidget(0, ResultPodCard(ResultPod("Error", plain=str(exc))))

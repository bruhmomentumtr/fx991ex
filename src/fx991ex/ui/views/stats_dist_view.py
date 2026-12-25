"""Statistics (1-Var, Regression) & Probability Distributions View (Casio Modes 6 & 7)."""

from __future__ import annotations

from fx991ex.ui.qt_compat import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ...core.smart_solver import ResultPod
from ...core.statistics import compute_distribution, compute_one_var_stats, compute_regression
from ..widgets.plot_canvas import MathPlotCanvas
from ..widgets.result_cards import ResultPodCard


class StatsDistView(QWidget):
    """Casio fx-991EX Mode 6 (Statistics) & Mode 7 (Distribution) with visual plots."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)

        tabs = QTabWidget()
        tabs.addTab(self._build_one_var_tab(), "1-Değişken İstatistik")
        tabs.addTab(self._build_regression_tab(), "Regresyon (2-Var Fit)")
        tabs.addTab(self._build_dist_tab(), "Olasılık Dağılımları (Dist)")
        root.addWidget(tabs)

    # --- Tab 1: 1-Var Stats ---
    def _build_one_var_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        lay.addWidget(QLabel("Veri noktaları (virgül, boşluk veya yeni satırla ayırın):"))
        self.onevar_in = QPlainTextEdit("12, 15, 18, 22, 22, 25, 29, 31, 35, 40")
        self.onevar_in.setMaximumHeight(80)
        lay.addWidget(self.onevar_in)

        btn = QPushButton("⚡ 1-Var İstatistik Hesapla")
        btn.setObjectName("PrimaryBtn")
        btn.clicked.connect(self._calc_one_var)
        lay.addWidget(btn)

        self.onevar_pod_holder = QVBoxLayout()
        lay.addLayout(self.onevar_pod_holder)

        self.hist_canvas = MathPlotCanvas(show_toolbar=False, height=270)
        lay.addWidget(self.hist_canvas, stretch=1)
        return w

    @staticmethod
    def _clear_box(lay: QVBoxLayout) -> None:
        while lay.count():
            it = lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()

    def _calc_one_var(self) -> None:
        self._clear_box(self.onevar_pod_holder)
        try:
            raw = self.onevar_in.toPlainText().replace(",", " ").replace(";", " ")
            vals = [float(tok) for tok in raw.split() if tok.strip()]
            st = compute_one_var_stats(vals)
            line1 = f"n = {st.n}  |  x̄ (Mean) = {st.mean:.6g}  |  Median = {st.median:.6g}  |  Mode = {st.mode:.6g}"
            line2 = f"σ (Pop) = {st.pop_std:.6g}  |  s (Sample) = {st.sample_std:.6g}  |  σ² = {st.pop_var:.6g}  |  s² = {st.sample_var:.6g}"
            line3 = f"Min = {st.min_val:.6g}  |  Q1 = {st.q1:.6g}  |  Q3 = {st.q3:.6g}  |  IQR = {st.iqr:.6g}  |  Max = {st.max_val:.6g}"
            line4 = f"∑x = {st.sum_x:.6g}  |  ∑x² = {st.sum_x2:.6g}  |  Skew = {st.skewness:.4g}  |  Kurtosis = {st.kurtosis:.4g}"
            self.onevar_pod_holder.addWidget(
                ResultPodCard(ResultPod("1-Var İstatistik Özeti", plain="\n".join([line1, line2, line3, line4]), highlight=True, badge="STAT"))
            )
            self.hist_canvas.plot_histogram(vals, f"Histogram (n={st.n}, μ={st.mean:.3g}, s={st.sample_std:.3g})")
        except Exception as exc:
            self.onevar_pod_holder.addWidget(ResultPodCard(ResultPod("Error", plain=str(exc))))

    # --- Tab 2: 2-Var Regression ---
    def _build_regression_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        r1 = QHBoxLayout()
        r1.addWidget(QLabel("X:"))
        self.reg_x = QLineEdit("1, 2, 3, 4, 5, 6")
        r1.addWidget(self.reg_x, stretch=1)
        r1.addWidget(QLabel("Y:"))
        self.reg_y = QLineEdit("2.1, 3.9, 6.2, 7.8, 10.1, 12.2")
        r1.addWidget(self.reg_y, stretch=1)
        lay.addLayout(r1)

        r2 = QHBoxLayout()
        r2.addWidget(QLabel("Model:"))
        self.reg_model = QComboBox()
        self.reg_model.addItems(["linear", "quadratic", "logarithmic", "exponential", "power", "inverse"])
        r2.addWidget(self.reg_model)
        r2.addWidget(QLabel("Tahmin (Predict x):"))
        self.reg_pred_x = QLineEdit("7")
        self.reg_pred_x.setFixedWidth(80)
        r2.addWidget(self.reg_pred_x)
        btn = QPushButton("⚡ Regresyon Hesapla")
        btn.setObjectName("PrimaryBtn")
        btn.clicked.connect(self._calc_regression)
        r2.addWidget(btn)
        r2.addStretch()
        lay.addLayout(r2)

        self.reg_pod_holder = QVBoxLayout()
        lay.addLayout(self.reg_pod_holder)

        self.reg_canvas = MathPlotCanvas(show_toolbar=True, height=280)
        lay.addWidget(self.reg_canvas, stretch=1)
        return w

    def _calc_regression(self) -> None:
        self._clear_box(self.reg_pod_holder)
        try:
            xs = [float(t) for t in self.reg_x.text().replace(",", " ").split() if t.strip()]
            ys = [float(t) for t in self.reg_y.text().replace(",", " ").split() if t.strip()]
            res = compute_regression(xs, ys, self.reg_model.currentText())
            pred_s = ""
            if self.reg_pred_x.text().strip():
                px = float(self.reg_pred_x.text().strip())
                pred_s = f"   |   ŷ({px:g}) = {res.predict(px):.6g}"
            txt = f"{res.equation_str}\nr = {res.r:.6f}   |   R² = {res.r2:.6f}   |   RMSE = {res.rmse:.6g}{pred_s}"
            self.reg_pod_holder.addWidget(ResultPodCard(ResultPod("Regresyon Modeli", plain=txt, highlight=True, badge=res.model_type.upper())))
            self.reg_canvas.plot_regression(res.x_data, res.y_data, res.x_curve, res.y_curve, res.equation_str)
        except Exception as exc:
            self.reg_pod_holder.addWidget(ResultPodCard(ResultPod("Error", plain=str(exc))))

    # --- Tab 3: Probability Distributions ---
    def _build_dist_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Dağılım:"))
        self.dist_combo = QComboBox()
        self.dist_combo.addItems(["normal", "binomial", "poisson", "student_t", "chi2"])
        self.dist_combo.currentTextChanged.connect(self._on_dist_changed)
        r1.addWidget(self.dist_combo)

        self.lbl_p1 = QLabel("μ:")
        self.dist_p1 = QLineEdit("0")
        self.dist_p1.setFixedWidth(70)
        self.lbl_p2 = QLabel("σ:")
        self.dist_p2 = QLineEdit("1")
        self.dist_p2.setFixedWidth(70)
        r1.addWidget(self.lbl_p1)
        r1.addWidget(self.dist_p1)
        r1.addWidget(self.lbl_p2)
        r1.addWidget(self.dist_p2)

        r1.addWidget(QLabel("x:"))
        self.dist_x = QLineEdit("1.96")
        self.dist_x.setFixedWidth(70)
        r1.addWidget(self.dist_x)

        r1.addWidget(QLabel("Üst x₂ (ops.):"))
        self.dist_x2 = QLineEdit("")
        self.dist_x2.setFixedWidth(70)
        r1.addWidget(self.dist_x2)

        r1.addWidget(QLabel("Inv p:"))
        self.dist_inv = QLineEdit("0.95")
        self.dist_inv.setFixedWidth(65)
        r1.addWidget(self.dist_inv)

        btn = QPushButton("⚡ Hesapla")
        btn.setObjectName("PrimaryBtn")
        btn.clicked.connect(self._calc_dist)
        r1.addWidget(btn)
        r1.addStretch()
        lay.addLayout(r1)

        self.dist_pod_holder = QVBoxLayout()
        lay.addLayout(self.dist_pod_holder)

        self.dist_canvas = MathPlotCanvas(show_toolbar=False, height=280)
        lay.addWidget(self.dist_canvas, stretch=1)
        return w

    def _on_dist_changed(self, name: str) -> None:
        cfg = {
            "normal": ("μ:", "0", "σ:", "1", True, "1.96"),
            "binomial": ("n:", "10", "p:", "0.5", True, "5"),
            "poisson": ("λ:", "4", "", "0", False, "3"),
            "student_t": ("df:", "10", "", "0", False, "1.81"),
            "chi2": ("df:", "5", "", "0", False, "9.24"),
        }[name]
        self.lbl_p1.setText(cfg[0])
        self.dist_p1.setText(cfg[1])
        self.lbl_p2.setText(cfg[2])
        self.dist_p2.setText(cfg[3])
        self.lbl_p2.setVisible(cfg[4])
        self.dist_p2.setVisible(cfg[4])
        self.dist_x.setText(cfg[5])

    def _calc_dist(self) -> None:
        self._clear_box(self.dist_pod_holder)
        try:
            name = self.dist_combo.currentText()
            v1 = float(self.dist_p1.text().strip() or "0")
            v2 = float(self.dist_p2.text().strip() or "1")
            if name == "normal":
                params = {"mu": v1, "sigma": v2}
            elif name == "binomial":
                params = {"n": v1, "p": v2}
            elif name == "poisson":
                params = {"lambda": v1}
            else:
                params = {"df": v1}

            xv = float(self.dist_x.text().strip() or "0")
            x2 = float(self.dist_x2.text().strip()) if self.dist_x2.text().strip() else None
            inv_p = float(self.dist_inv.text().strip()) if self.dist_inv.text().strip() else None

            res = compute_distribution(name, params, xv, x_upper=x2, inv_p=inv_p)
            parts = [
                f"PDF/PMF(x) = {res.pdf_or_pmf:.6g}",
                f"P(X ≤ x) = {res.cdf_lower:.6g}",
                f"P(X ≥ x) = {res.cdf_upper:.6g}",
            ]
            if res.cdf_between is not None:
                parts.append(f"P(x₁ ≤ X ≤ x₂) = {res.cdf_between:.6g}")
            if res.inverse_val is not None:
                parts.append(f"InvCDF({inv_p}) = {res.inverse_val:.6g}")
            parts.append(f"Mean = {res.mean:.5g}, Std = {res.std:.5g}")
            self.dist_pod_holder.addWidget(
                ResultPodCard(ResultPod(f"{res.name} Dağılım Sonuçları", plain="  |  ".join(parts), highlight=True, badge="DIST"))
            )
            self.dist_canvas.plot_distribution(res.x_plot, res.y_plot, xv, x2, res.discrete, f"{res.name} Distribution")
        except Exception as exc:
            self.dist_pod_holder.addWidget(ResultPodCard(ResultPod("Error", plain=str(exc))))

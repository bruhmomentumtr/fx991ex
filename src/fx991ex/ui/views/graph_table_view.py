"""2D, Polar, Parametric, 3D Surface Graphing & Casio fx-991EX Function Table View."""

from __future__ import annotations

import csv

import numpy as np
import sympy as sp

from fx991ex.ui.qt_compat import (
    QDoubleSpinBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ...core.parser import parse_math
from ...core.smart_solver import PlotSpec
from ...i18n import tr
from ..widgets.plot_canvas import MathPlotCanvas


class GraphTableView(QWidget):
    """Interactive 2D/Polar/Parametric/3D plotter + Casio Mode 9 Function Table with CSV export."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(8)

        tabs = QTabWidget()
        tabs.addTab(self._build_2d_tab(), "2D Grafik && Tablo (f, g)")
        tabs.addTab(self._build_polar_param_tab(), "Polar && Parametrik")
        tabs.addTab(self._build_3d_tab(), "3D Yüzey z = f(x,y)")
        root.addWidget(tabs)

    # --- Tab 1: 2D Plot + Casio fx-991EX Table Mode ---
    def _build_2d_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        r1 = QHBoxLayout()
        r1.addWidget(QLabel("f(x) ="))
        self.fx_edit = QLineEdit("sin(x) * exp(-0.15*x)")
        r1.addWidget(self.fx_edit, stretch=1)
        r1.addWidget(QLabel("g(x) ="))
        self.gx_edit = QLineEdit("cos(x)")
        r1.addWidget(self.gx_edit, stretch=1)
        lay.addLayout(r1)

        r2 = QHBoxLayout()
        r2.addWidget(QLabel("Start:"))
        self.x_min = QDoubleSpinBox()
        self.x_min.setRange(-1000, 1000)
        self.x_min.setValue(-10.0)
        r2.addWidget(self.x_min)

        r2.addWidget(QLabel("End:"))
        self.x_max = QDoubleSpinBox()
        self.x_max.setRange(-1000, 1000)
        self.x_max.setValue(10.0)
        r2.addWidget(self.x_max)

        r2.addWidget(QLabel("Step:"))
        self.x_step = QDoubleSpinBox()
        self.x_step.setRange(0.01, 100)
        self.x_step.setValue(0.5)
        r2.addWidget(self.x_step)

        plot_btn = QPushButton(f"📈 {tr('plot')}")
        plot_btn.setObjectName("PrimaryBtn")
        plot_btn.clicked.connect(self._plot_2d_and_table)
        r2.addWidget(plot_btn)

        csv_btn = QPushButton(tr("export_csv"))
        csv_btn.clicked.connect(self._export_table_csv)
        r2.addWidget(csv_btn)
        r2.addStretch()
        lay.addLayout(r2)

        body = QHBoxLayout()
        self.canvas_2d = MathPlotCanvas(show_toolbar=True, height=340)
        body.addWidget(self.canvas_2d, stretch=3)

        self.val_table = QTableWidget(0, 3)
        self.val_table.setHorizontalHeaderLabels(["x", "f(x)", "g(x)"])
        self.val_table.horizontalHeader().setStretchLastSection(True)
        self.val_table.setColumnWidth(0, 56)
        self.val_table.setColumnWidth(1, 95)
        self.val_table.setMinimumWidth(260)
        self.val_table.setMaximumWidth(340)
        body.addWidget(self.val_table, stretch=1)
        lay.addLayout(body, stretch=1)

        self._plot_2d_and_table()
        return w

    def _plot_2d_and_table(self) -> None:
        try:
            x_sym = sp.Symbol("x")
            exprs: list[tuple[sp.Expr, str]] = []
            f_fn = g_fn = None

            if self.fx_edit.text().strip():
                fe = parse_math(self.fx_edit.text().strip(), angle_mode="RAD")
                exprs.append((fe, f"f(x) = {self.fx_edit.text().strip()}"))
                f_fn = sp.lambdify(x_sym, fe, modules=["numpy"])

            if self.gx_edit.text().strip():
                ge = parse_math(self.gx_edit.text().strip(), angle_mode="RAD")
                exprs.append((ge, f"g(x) = {self.gx_edit.text().strip()}"))
                g_fn = sp.lambdify(x_sym, ge, modules=["numpy"])

            lo, hi, st = self.x_min.value(), self.x_max.value(), self.x_step.value()
            if hi <= lo:
                hi = lo + 10.0

            self.canvas_2d.plot_spec(PlotSpec(expressions=exprs, var=x_sym, x_range=(lo, hi), title="2D Function Graph"))

            xs = np.arange(lo, hi + st * 0.5, st)[:200]
            self.val_table.setRowCount(len(xs))
            for r, xv in enumerate(xs):
                self.val_table.setItem(r, 0, QTableWidgetItem(f"{xv:.4g}"))
                for c, fn in [(1, f_fn), (2, g_fn)]:
                    if fn is None:
                        self.val_table.setItem(r, c, QTableWidgetItem("—"))
                    else:
                        try:
                            yv = float(np.real(fn(xv)))
                            self.val_table.setItem(r, c, QTableWidgetItem(f"{yv:.6g}" if np.isfinite(yv) else "undef"))
                        except Exception:
                            self.val_table.setItem(r, c, QTableWidgetItem("err"))
        except Exception as exc:
            QMessageBox.warning(self, tr("error_title"), str(exc))

    def _export_table_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export Table CSV", "function_table.csv", "CSV (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["x", "f(x)", "g(x)"])
            for r in range(self.val_table.rowCount()):
                writer.writerow([self.val_table.item(r, c).text() if self.val_table.item(r, c) else "" for c in range(3)])

    # --- Tab 2: Polar & Parametric ---
    def _build_polar_param_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        r_pol = QHBoxLayout()
        r_pol.addWidget(QLabel("Polar r(t) ="))
        self.polar_edit = QLineEdit("1 + cos(3*t)")
        r_pol.addWidget(self.polar_edit, stretch=1)
        b_pol = QPushButton("Polar Çiz")
        b_pol.setObjectName("PrimaryBtn")
        b_pol.clicked.connect(self._plot_polar)
        r_pol.addWidget(b_pol)
        lay.addLayout(r_pol)

        r_par = QHBoxLayout()
        r_par.addWidget(QLabel("Parametrik x(t) ="))
        self.par_x = QLineEdit("16*sin(t)^3")
        r_par.addWidget(self.par_x, stretch=1)
        r_par.addWidget(QLabel("y(t) ="))
        self.par_y = QLineEdit("13*cos(t) - 5*cos(2*t) - 2*cos(3*t) - cos(4*t)")
        r_par.addWidget(self.par_y, stretch=1)
        b_par = QPushButton("Parametrik Çiz")
        b_par.setObjectName("EmeraldBtn")
        b_par.clicked.connect(self._plot_param)
        r_par.addWidget(b_par)
        lay.addLayout(r_par)

        self.canvas_pp = MathPlotCanvas(show_toolbar=True, height=360)
        lay.addWidget(self.canvas_pp, stretch=1)
        return w

    def _plot_polar(self) -> None:
        try:
            t = sp.Symbol("t")
            expr = parse_math(self.polar_edit.text().strip(), angle_mode="RAD")
            self.canvas_pp.plot_polar(expr, t, 0.0, 2 * np.pi)
        except Exception as exc:
            QMessageBox.warning(self, tr("error_title"), str(exc))

    def _plot_param(self) -> None:
        try:
            t = sp.Symbol("t")
            xe = parse_math(self.par_x.text().strip(), angle_mode="RAD")
            ye = parse_math(self.par_y.text().strip(), angle_mode="RAD")
            self.canvas_pp.plot_parametric(xe, ye, t, 0.0, 2 * np.pi)
        except Exception as exc:
            QMessageBox.warning(self, tr("error_title"), str(exc))

    # --- Tab 3: 3D Surface ---
    def _build_3d_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        r = QHBoxLayout()
        r.addWidget(QLabel("z = f(x, y) ="))
        self.z_edit = QLineEdit("sin(sqrt(x^2 + y^2)) / (sqrt(x^2 + y^2) + 0.1)")
        r.addWidget(self.z_edit, stretch=1)
        b = QPushButton("3D Çiz")
        b.setObjectName("PrimaryBtn")
        b.clicked.connect(self._plot_3d)
        r.addWidget(b)
        lay.addLayout(r)

        self.canvas_3d = MathPlotCanvas(show_toolbar=True, height=380)
        lay.addWidget(self.canvas_3d, stretch=1)
        return w

    def _plot_3d(self) -> None:
        try:
            expr = parse_math(self.z_edit.text().strip(), angle_mode="RAD")
            self.canvas_3d.plot_3d_surface(expr, (-6, 6), (-6, 6))
        except Exception as exc:
            QMessageBox.warning(self, tr("error_title"), str(exc))

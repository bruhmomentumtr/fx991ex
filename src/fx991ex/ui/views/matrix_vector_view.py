"""Matrix (up to 6x6) and Vector (2D/3D) Linear Algebra Studio View (Casio Modes 4 & 5)."""

from __future__ import annotations

import sympy as sp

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

from ...core.linear_algebra import (
    analyze_matrix,
    analyze_vectors,
    matrix_binary_op,
    matrix_power,
    parse_matrix_grid,
)
from ...core.parser import safe_to_latex, try_float
from ...core.smart_solver import ResultPod
from ..widgets.plot_canvas import MathPlotCanvas
from ..widgets.result_cards import ResultPodCard, StepByStepWidget


class MatrixVectorView(QWidget):
    """Casio fx-991EX Mode 4 (Matrix) & Mode 5 (Vector) with RREF, Eigen, LU & SVD."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)

        tabs = QTabWidget()
        tabs.addTab(self._build_matrix_tab(), "Matrisler (A, B — 6×6)")
        tabs.addTab(self._build_vector_tab(), "Vektörler (2D / 3D)")
        root.addWidget(tabs)

    @staticmethod
    def _clear_lay(lay: QVBoxLayout) -> None:
        while lay.count() > 1:
            it = lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()

    def _build_matrix_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        # Size selectors
        top = QHBoxLayout()
        top.addWidget(QLabel("Matris A:"))
        self.a_rows = QSpinBox()
        self.a_rows.setRange(1, 6)
        self.a_rows.setValue(3)
        self.a_cols = QSpinBox()
        self.a_cols.setRange(1, 6)
        self.a_cols.setValue(3)
        top.addWidget(self.a_rows)
        top.addWidget(QLabel("×"))
        top.addWidget(self.a_cols)

        top.addSpacing(18)
        top.addWidget(QLabel("Matris B:"))
        self.b_rows = QSpinBox()
        self.b_rows.setRange(1, 6)
        self.b_rows.setValue(3)
        self.b_cols = QSpinBox()
        self.b_cols.setRange(1, 6)
        self.b_cols.setValue(3)
        top.addWidget(self.b_rows)
        top.addWidget(QLabel("×"))
        top.addWidget(self.b_cols)
        top.addStretch()
        lay.addLayout(top)

        # Two editable tables side by side
        grids = QHBoxLayout()
        self.tbl_a = QTableWidget()
        self.tbl_a.setMaximumHeight(175)
        self.tbl_b = QTableWidget()
        self.tbl_b.setMaximumHeight(175)
        grids.addWidget(self.tbl_a)
        grids.addWidget(self.tbl_b)
        lay.addLayout(grids)

        self.a_rows.valueChanged.connect(self._resize_tables)
        self.a_cols.valueChanged.connect(self._resize_tables)
        self.b_rows.valueChanged.connect(self._resize_tables)
        self.b_cols.valueChanged.connect(self._resize_tables)
        self._resize_tables()

        # Action buttons
        ops = QHBoxLayout()
        for label, cb, obj in [
            ("Analiz A (Det/Inv/RREF/Eigen)", self._analyze_a, "PrimaryBtn"),
            ("A + B", lambda: self._binary("+"), ""),
            ("A − B", lambda: self._binary("-"), ""),
            ("A × B", lambda: self._binary("*"), "EmeraldBtn"),
            ("A²", lambda: self._pow_a(2), ""),
            ("A³", lambda: self._pow_a(3), ""),
            ("A⁻¹", self._inv_a, ""),
        ]:
            b = QPushButton(label)
            if obj:
                b.setObjectName(obj)
            b.clicked.connect(cb)
            ops.addWidget(b)
        ops.addStretch()
        lay.addLayout(ops)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        cont = QWidget()
        self.mat_res_lay = QVBoxLayout(cont)
        self.mat_res_lay.addStretch()
        scroll.setWidget(cont)
        lay.addWidget(scroll, stretch=1)
        return w

    def _resize_tables(self) -> None:
        sample_a = [["2", "1", "0"], ["1", "3", "1"], ["0", "1", "2"]]
        sample_b = [["1", "0", "2"], ["0", "1", "1"], ["2", "1", "0"]]
        for tbl, r_cnt, c_cnt, smp in [
            (self.tbl_a, self.a_rows.value(), self.a_cols.value(), sample_a),
            (self.tbl_b, self.b_rows.value(), self.b_cols.value(), sample_b),
        ]:
            tbl.setRowCount(r_cnt)
            tbl.setColumnCount(c_cnt)
            for r in range(r_cnt):
                for c in range(c_cnt):
                    if tbl.item(r, c) is None:
                        v = smp[r][c] if (r < 3 and c < 3) else ("1" if r == c else "0")
                        tbl.setItem(r, c, QTableWidgetItem(v))

    @staticmethod
    def _read_table(tbl: QTableWidget) -> sp.Matrix:
        rows = []
        for r in range(tbl.rowCount()):
            row = []
            for c in range(tbl.columnCount()):
                it = tbl.item(r, c)
                row.append(it.text().strip() if it and it.text().strip() else "0")
            rows.append(row)
        return parse_matrix_grid(rows)

    def _analyze_a(self) -> None:
        self._clear_lay(self.mat_res_lay)
        try:
            A = self._read_table(self.tbl_a)
            rep = analyze_matrix(A)
            idx = 0
            summary = f"Shape: {rep.shape[0]}×{rep.shape[1]}  |  Rank: {rep.rank}"
            if rep.determinant is not None:
                summary += f"  |  det(A) = {rep.determinant}  |  tr(A) = {rep.trace}"
            if rep.svd_singular_values:
                sv_s = ", ".join(f"{v:.4g}" for v in rep.svd_singular_values)
                summary += f"  |  SVD σ = [{sv_s}]"
            self.mat_res_lay.insertWidget(idx, ResultPodCard(ResultPod("Matris A Özeti", plain=summary, highlight=True, badge="MATRIX")))
            idx += 1
            if rep.inverse is not None:
                self.mat_res_lay.insertWidget(idx, ResultPodCard(ResultPod("A⁻¹ (Ters Matris)", latex=safe_to_latex(rep.inverse), plain=str(rep.inverse))))
                idx += 1
            if rep.rref is not None:
                self.mat_res_lay.insertWidget(idx, ResultPodCard(ResultPod("RREF", latex=safe_to_latex(rep.rref), plain=str(rep.rref))))
                idx += 1
            if rep.eigenvalues:
                eig_tex = ",\\quad ".join(f"\\lambda = {safe_to_latex(k)}\\ (m={v})" for k, v in rep.eigenvalues.items())
                self.mat_res_lay.insertWidget(idx, ResultPodCard(ResultPod("Özdeğerler (Eigenvalues)", latex=eig_tex, plain=str(rep.eigenvalues))))
                idx += 1
            if rep.steps:
                self.mat_res_lay.insertWidget(idx, StepByStepWidget(rep.steps, expanded=True))
        except Exception as exc:
            self.mat_res_lay.insertWidget(0, ResultPodCard(ResultPod("Error", plain=str(exc))))

    def _binary(self, op: str) -> None:
        self._clear_lay(self.mat_res_lay)
        try:
            A = self._read_table(self.tbl_a)
            B = self._read_table(self.tbl_b)
            R = matrix_binary_op(A, B, op)
            self.mat_res_lay.insertWidget(0, ResultPodCard(ResultPod(f"A {op} B", latex=safe_to_latex(R), plain=str(R), highlight=True)))
        except Exception as exc:
            self.mat_res_lay.insertWidget(0, ResultPodCard(ResultPod("Error", plain=str(exc))))

    def _pow_a(self, p: int) -> None:
        self._clear_lay(self.mat_res_lay)
        try:
            A = self._read_table(self.tbl_a)
            R = matrix_power(A, p)
            self.mat_res_lay.insertWidget(0, ResultPodCard(ResultPod(f"A^{p}", latex=safe_to_latex(R), plain=str(R), highlight=True)))
        except Exception as exc:
            self.mat_res_lay.insertWidget(0, ResultPodCard(ResultPod("Error", plain=str(exc))))

    def _inv_a(self) -> None:
        self._clear_lay(self.mat_res_lay)
        try:
            A = self._read_table(self.tbl_a)
            R = sp.simplify(A.inv())
            self.mat_res_lay.insertWidget(0, ResultPodCard(ResultPod("A⁻¹", latex=safe_to_latex(R), plain=str(R), highlight=True)))
        except Exception as exc:
            self.mat_res_lay.insertWidget(0, ResultPodCard(ResultPod("Error", plain=str(exc))))

    # --- Tab 2: Vector Calculator ---
    def _build_vector_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Vektör u (virgülle ayır):"))
        self.u_edit = QLineEdit("3, 4, 0")
        r1.addWidget(self.u_edit, stretch=1)
        r1.addWidget(QLabel("Vektör v:"))
        self.v_edit = QLineEdit("1, 2, 2")
        r1.addWidget(self.v_edit, stretch=1)
        b = QPushButton("⚡ Vektör Analizi")
        b.setObjectName("PrimaryBtn")
        b.clicked.connect(self._analyze_vec)
        r1.addWidget(b)
        lay.addLayout(r1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        cont = QWidget()
        self.vec_res_lay = QVBoxLayout(cont)
        self.vec_res_lay.addStretch()
        scroll.setWidget(cont)
        lay.addWidget(scroll, stretch=1)
        return w

    def _analyze_vec(self) -> None:
        self._clear_lay(self.vec_res_lay)
        try:
            u_vals = [x.strip() for x in self.u_edit.text().split(",") if x.strip()]
            v_vals = [x.strip() for x in self.v_edit.text().split(",") if x.strip()]
            rep = analyze_vectors(u_vals, v_vals if len(v_vals) == len(u_vals) else None)
            idx = 0
            self.vec_res_lay.insertWidget(
                idx,
                ResultPodCard(
                    ResultPod(
                        "|u| & Birim Vektör û",
                        latex=f"\\|u\\| = {safe_to_latex(rep.norm_u)},\\quad \\hat{{u}} = \\left({', '.join(safe_to_latex(c) for c in rep.unit_u)}\\right)",
                        plain=f"|u| = {rep.norm_u}, unit(u) = {rep.unit_u}",
                        highlight=True,
                    )
                ),
            )
            idx += 1
            if rep.dot is not None:
                ang_s = f"{rep.angle_deg:.4f}° ({rep.angle_rad:.4f} rad)" if rep.angle_deg is not None else "—"
                self.vec_res_lay.insertWidget(
                    idx,
                    ResultPodCard(
                        ResultPod(
                            "İç Çarpım (Dot), Açı & Uzaklık",
                            plain=f"u · v = {rep.dot}   |   θ = {ang_s}   |   |u - v| = {rep.distance}   |   proj_v(u) = {rep.projection_u_on_v}",
                        )
                    ),
                )
                idx += 1
            if rep.cross is not None:
                self.vec_res_lay.insertWidget(
                    idx,
                    ResultPodCard(
                        ResultPod(
                            "Dış Çarpım (Cross Product u × v)",
                            latex=f"u \\times v = \\left({', '.join(safe_to_latex(c) for c in rep.cross)}\\right)",
                            plain=f"u x v = {rep.cross}",
                        )
                    ),
                )
                idx += 1
            if len(rep.u) == 2:
                uf = [try_float(c) or 0.0 for c in rep.u]
                vf = [try_float(c) or 0.0 for c in rep.v] if rep.v else None
                canvas = MathPlotCanvas(show_toolbar=False, height=260)
                canvas.plot_vectors_2d(uf, vf)
                self.vec_res_lay.insertWidget(idx, canvas)
        except Exception as exc:
            self.vec_res_lay.insertWidget(0, ResultPodCard(ResultPod("Error", plain=str(exc))))

"""Complex Numbers (Argand + nth Roots) and Programmer Base-N + IEEE-754 View (Modes 2 & 3)."""

from __future__ import annotations

from fx991ex.ui.qt_compat import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ...core.base_n import bitwise_op, format_base_n, inspect_ieee754, parse_base_int
from ...core.complex_math import analyze_complex, complex_nth_roots
from ...core.smart_solver import ResultPod
from ..widgets.plot_canvas import MathPlotCanvas
from ..widgets.result_cards import ResultPodCard


class ComplexBaseView(QWidget):
    """Casio fx-991EX Mode 2 (CMPLX) + Mode 3 (Base-N) + IEEE-754 Floating-Point Inspector."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)

        tabs = QTabWidget()
        tabs.addTab(self._build_complex_tab(), "Kompleks Sayılar (CMPLX + Argand)")
        tabs.addTab(self._build_base_tab(), "Base-N (DEC / HEX / BIN / OCT + IEEE-754)")
        root.addWidget(tabs)

    @staticmethod
    def _clear_box(lay: QVBoxLayout) -> None:
        while lay.count():
            it = lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()

    # --- Tab 1: Complex Numbers ---
    def _build_complex_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(8)

        r1 = QHBoxLayout()
        r1.addWidget(QLabel("z ="))
        self.z_edit = QLineEdit("(3 + 4i) / (1 - 2i)")
        self.z_edit.setObjectName("SmartInput")
        self.z_edit.returnPressed.connect(self._eval_complex)
        r1.addWidget(self.z_edit, stretch=1)

        r1.addWidget(QLabel("n. Kökler (z^(1/n)):"))
        self.root_n = QSpinBox()
        self.root_n.setRange(1, 12)
        self.root_n.setValue(3)
        r1.addWidget(self.root_n)

        btn = QPushButton("⚡ Analiz Et")
        btn.setObjectName("PrimaryBtn")
        btn.clicked.connect(self._eval_complex)
        r1.addWidget(btn)

        btn_r = QPushButton("n. Kökleri Bul")
        btn_r.setObjectName("EmeraldBtn")
        btn_r.clicked.connect(self._eval_roots)
        r1.addWidget(btn_r)
        lay.addLayout(r1)

        self.cmplx_pods = QVBoxLayout()
        lay.addLayout(self.cmplx_pods)

        self.argand_canvas = MathPlotCanvas(show_toolbar=False, height=280)
        lay.addWidget(self.argand_canvas, stretch=1)
        return w

    def _eval_complex(self) -> None:
        self._clear_box(self.cmplx_pods)
        try:
            rep = analyze_complex(self.z_edit.text().strip(), "DEG")
            self.cmplx_pods.addWidget(
                ResultPodCard(
                    ResultPod(
                        "Kompleks Analiz (a + bi  ↔  r∠θ)",
                        latex=f"z = {rep.z_latex} = {rep.euler_latex}",
                        plain=(
                            f"Rectangular: {rep.rectangular_str}   |   Polar: {rep.polar_deg_str} ({rep.polar_rad_str})\n"
                            f"|z| = {rep.modulus_exact} (≈ {rep.modulus:.6g})   |   arg(z) = {rep.arg_deg:.4f}°   |   z̄ = {rep.conjugate}"
                        ),
                        highlight=True,
                        badge="CMPLX",
                    )
                )
            )
            self.argand_canvas.plot_argand([(rep.real, rep.imag, "z"), (rep.real, -rep.imag, "z̄")])
        except Exception as exc:
            self.cmplx_pods.addWidget(ResultPodCard(ResultPod("Error", plain=str(exc))))

    def _eval_roots(self) -> None:
        self._clear_box(self.cmplx_pods)
        try:
            n = self.root_n.value()
            roots = complex_nth_roots(self.z_edit.text().strip(), n, "DEG")
            lines = [lbl for _, _, lbl in roots]
            self.cmplx_pods.addWidget(
                ResultPodCard(ResultPod(f"De Moivre {n}. Dereceden Kökler", plain="\n".join(lines), highlight=True, badge=f"z^(1/{n})"))
            )
            self.argand_canvas.plot_argand([(re_k, im_k, f"w{i}") for i, (re_k, im_k, _) in enumerate(roots)])
        except Exception as exc:
            self.cmplx_pods.addWidget(ResultPodCard(ResultPod("Error", plain=str(exc))))

    # --- Tab 2: Programmer Base-N & IEEE-754 ---
    def _build_base_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(10)

        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Sayı A:"))
        self.base_a = QLineEdit("255")
        r1.addWidget(self.base_a)

        self.base_in_mode = QComboBox()
        self.base_in_mode.addItems(["DEC (10)", "HEX (16)", "BIN (2)", "OCT (8)"])
        r1.addWidget(self.base_in_mode)

        self.bit_combo = QComboBox()
        self.bit_combo.addItems(["32-bit", "16-bit", "8-bit", "64-bit"])
        r1.addWidget(self.bit_combo)

        self.bit_op = QComboBox()
        self.bit_op.addItems(["CONVERT", "AND", "OR", "XOR", "XNOR", "NAND", "NOT", "NEG", "SHL", "SHR", "ADD", "SUB", "MUL"])
        r1.addWidget(self.bit_op)

        r1.addWidget(QLabel("Sayı B:"))
        self.base_b = QLineEdit("15")
        r1.addWidget(self.base_b)

        btn = QPushButton("⚡ Hesapla")
        btn.setObjectName("PrimaryBtn")
        btn.clicked.connect(self._eval_base)
        r1.addWidget(btn)
        lay.addLayout(r1)

        self.base_pods = QVBoxLayout()
        lay.addLayout(self.base_pods)

        # IEEE-754 Floating Point Inspector
        r2 = QHBoxLayout()
        r2.addWidget(QLabel("IEEE-754 Float İnceleyici:"))
        self.ieee_edit = QLineEdit("3.14159265")
        r2.addWidget(self.ieee_edit)
        self.ieee_prec = QComboBox()
        self.ieee_prec.addItems(["Float32 (Single)", "Float64 (Double)"])
        r2.addWidget(self.ieee_prec)
        b_ieee = QPushButton("Bitleri Çöz")
        b_ieee.setObjectName("EmeraldBtn")
        b_ieee.clicked.connect(self._eval_ieee)
        r2.addWidget(b_ieee)
        lay.addLayout(r2)

        self.ieee_pods = QVBoxLayout()
        lay.addLayout(self.ieee_pods)
        lay.addStretch()

        self._eval_base()
        self._eval_ieee()
        return w

    def _eval_base(self) -> None:
        self._clear_box(self.base_pods)
        try:
            base_map = {0: 10, 1: 16, 2: 2, 3: 8}
            base = base_map[self.base_in_mode.currentIndex()]
            bits = int(self.bit_combo.currentText().split("-")[0])
            a = parse_base_int(self.base_a.text(), base)
            op = self.bit_op.currentText()
            if op == "CONVERT":
                rep = format_base_n(a, bits)
            else:
                b = parse_base_int(self.base_b.text(), base)
                rep = bitwise_op(a, b, op, bits)

            txt = (
                f"DEC (Signed):   {rep.dec_signed}   |   DEC (Unsigned): {rep.dec_unsigned}\n"
                f"HEX:            {rep.hex_str}   |   OCT: {rep.oct_str}   |   ASCII: {rep.ascii_char}\n"
                f"BIN ({rep.bit_width}-bit): {rep.bin_grouped}"
            )
            self.base_pods.addWidget(ResultPodCard(ResultPod(f"Base-N Sonucu ({op})", plain=txt, highlight=True, badge=f"{bits}-BIT")))
        except Exception as exc:
            self.base_pods.addWidget(ResultPodCard(ResultPod("Error", plain=str(exc))))

    def _eval_ieee(self) -> None:
        self._clear_box(self.ieee_pods)
        try:
            val = float(self.ieee_edit.text().strip())
            dbl = self.ieee_prec.currentIndex() == 1
            rep = inspect_ieee754(val, double_precision=dbl)
            txt = (
                f"Hex: {rep.hex_repr}   |   Sign: {rep.sign_bit}   |   Exponent (unbiased): {rep.exponent_unbiased}\n"
                f"Exponent bits: {rep.exponent_bits}\n"
                f"Mantissa bits: {rep.mantissa_bits}"
            )
            self.ieee_pods.addWidget(ResultPodCard(ResultPod(f"IEEE-754 ({rep.bits}-bit)", plain=txt, badge="FLOAT")))
        except Exception as exc:
            self.ieee_pods.addWidget(ResultPodCard(ResultPod("Error", plain=str(exc))))

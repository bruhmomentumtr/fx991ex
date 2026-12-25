"""Interactive Casio fx-991EX ClassWiz Keypad with 4-Way D-Pad & 2D Visual Templates."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QPushButton, QVBoxLayout, QWidget


@dataclass(frozen=True)
class KeyDef:
    label: str
    payload: str  # char to insert, or "tpl:<kind>" for 2D template, or "act:<name>"
    shift_label: str = ""
    shift_payload: str = ""
    alpha_label: str = ""
    alpha_payload: str = ""
    style_id: str = "KeyFn"


SCI_ROWS: list[list[KeyDef]] = [
    [
        KeyDef("a/b", "tpl:frac", "□/□", "tpl:frac_empty", "", "", "KeyFn"),
        KeyDef("√□", "tpl:sqrt", "³√□", "tpl:cbrt", "", "", "KeyFn"),
        KeyDef("x²", "tpl:sq", "x³", "tpl:cube", "", "", "KeyFn"),
        KeyDef("x^□", "tpl:pow", "ⁿ√□", "tpl:nroot", "", "", "KeyFn"),
        KeyDef("log□", "tpl:log_base", "10^□", "tpl:pow10", "", "", "KeyFn"),
        KeyDef("ln", "tpl:fn:ln", "e^□", "tpl:exp_e", "e", "e", "KeyFn"),
    ],
    [
        KeyDef("(-)", "−", "|□|", "tpl:abs", "A", "A", "KeyFn"),
        KeyDef("° ′ ″", "°", "∠", "∠", "B", "B", "KeyFn"),
        KeyDef("x⁻¹", "tpl:inv", "x!", "!", "C", "C", "KeyFn"),
        KeyDef("sin", "tpl:fn:sin", "sin⁻¹", "tpl:fn:asin", "D", "D", "KeyFn"),
        KeyDef("cos", "tpl:fn:cos", "cos⁻¹", "tpl:fn:acos", "E", "E", "KeyFn"),
        KeyDef("tan", "tpl:fn:tan", "tan⁻¹", "tpl:fn:atan", "F", "F", "KeyFn"),
    ],
    [
        KeyDef("(□)", "tpl:parens", "%", "%", "x", "x", "KeyFn"),
        KeyDef("d/dx", "tpl:deriv", "lim", "tpl:limit", "y", "y", "KeyFn"),
        KeyDef("∫ₐᵇ", "tpl:int_def", "∫ dx", "tpl:int_indef", "t", "t", "KeyFn"),
        KeyDef("∑", "tpl:sum", "∏", "tpl:prod", "k", "k", "KeyFn"),
        KeyDef("[2×2]", "tpl:mat2", "[3×3]", "tpl:mat3", "i", "i", "KeyFn"),
        KeyDef("log", "tpl:fn:log", "π", "π", "=", "=", "KeyFn"),
    ],
]

NUM_ROWS: list[list[KeyDef]] = [
    [
        KeyDef("7", "7", "≤", "≤", "", "", "KeyNum"),
        KeyDef("8", "8", "≥", "≥", "", "", "KeyNum"),
        KeyDef("9", "9", "∞", "∞", "", "", "KeyNum"),
        KeyDef("DEL", "act:del", "TAB", "act:tab", "", "", "KeyDanger"),
        KeyDef("AC", "act:ac", "CLR", "act:ac", "", "", "KeyDanger"),
    ],
    [
        KeyDef("4", "4", "<", "<", "", "", "KeyNum"),
        KeyDef("5", "5", ">", ">", "", "", "KeyNum"),
        KeyDef("6", "6", ",", ",", "", "", "KeyNum"),
        KeyDef("×", "×", "nCr", "tpl:text:nCr(", "", "", "KeyOp"),
        KeyDef("÷", "tpl:frac", "nPr", "tpl:text:nPr(", "", "", "KeyOp"),
    ],
    [
        KeyDef("1", "1", "x", "x", "", "", "KeyNum"),
        KeyDef("2", "2", "y", "y", "", "", "KeyNum"),
        KeyDef("3", "3", "i", "i", "", "", "KeyNum"),
        KeyDef("+", "+", "e", "e", "", "", "KeyOp"),
        KeyDef("−", "−", "θ", "θ", "", "", "KeyOp"),
    ],
    [
        KeyDef("0", "0", "π", "π", "", "", "KeyNum"),
        KeyDef(".", ".", "°", "°", "", "", "KeyNum"),
        KeyDef("×10ˣ", "tpl:pow10", "π", "π", "e", "e", "KeyNum"),
        KeyDef("Ans", "tpl:text:Ans", "PreAns", "tpl:text:PreAns", "=", "=", "KeyFn"),
        KeyDef("=", "act:eval", "≈", "act:eval", "=", "=", "KeyEq"),
    ],
]


class ClassWizKeypad(QWidget):
    """Authentic Casio fx-991EX interactive keypad with 4-way D-pad & 2D template emitters."""

    insert_char = Signal(str)
    template_triggered = Signal(str)
    nav_triggered = Signal(str)
    action_triggered = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._shift = False
        self._alpha = False
        self._key_buttons: list[tuple[QPushButton, KeyDef]] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        # --- Top Cluster: SHIFT/ALPHA/S<=>D/FACT on Left + Authentic Casio 4-Way D-Pad on Right ---
        top_cluster = QHBoxLayout()
        top_cluster.setSpacing(6)

        left_mods = QGridLayout()
        left_mods.setSpacing(5)

        self.shift_btn = QPushButton("SHIFT")
        self.shift_btn.setObjectName("KeyShift")
        self.shift_btn.setCheckable(True)
        self.shift_btn.clicked.connect(self._toggle_shift)
        left_mods.addWidget(self.shift_btn, 0, 0)

        self.alpha_btn = QPushButton("ALPHA")
        self.alpha_btn.setObjectName("KeyAlpha")
        self.alpha_btn.setCheckable(True)
        self.alpha_btn.clicked.connect(self._toggle_alpha)
        left_mods.addWidget(self.alpha_btn, 0, 1)

        for (r, c), label, act, tip in [
            ((0, 2), "x", "ch:x", "Değişken x ekle"),
            ((1, 0), "S⇔D", "act:sd", "Kesin / Ondalık geçişi"),
            ((1, 1), "FACT", "act:fact", "Asal çarpanlara ayır"),
            ((1, 2), "=", "ch:=", "Denklem için '=' ekle"),
        ]:
            btn = QPushButton(label)
            btn.setObjectName("KeyFn")
            btn.setToolTip(tip)
            if act.startswith("ch:"):
                ch = act.split(":", 1)[1]
                btn.clicked.connect(lambda _c=False, v=ch: self.insert_char.emit(v))
            else:
                a = act.split(":", 1)[1]
                btn.clicked.connect(lambda _c=False, v=a: self.action_triggered.emit(v))
            left_mods.addWidget(btn, r, c)

        top_cluster.addLayout(left_mods, stretch=3)

        # Authentic Casio 4-Way D-Pad (▲ ▼ ◄ ► + TAB)
        dpad = QGridLayout()
        dpad.setSpacing(3)
        for (r, c), sym, nav, tip in [
            ((0, 1), "▲", "up", "Yukarı kutuya git (Pay / Üst sınır)"),
            ((1, 0), "◄", "left", "Sola git"),
            ((1, 1), "⇥", "tab", "Sonraki boş kutuya atla (Tab)"),
            ((1, 2), "►", "right", "Sağa git"),
            ((2, 1), "▼", "down", "Aşağı kutuya git (Payda / Alt sınır)"),
        ]:
            b = QPushButton(sym)
            b.setObjectName("KeyOp" if nav != "tab" else "KeyFn")
            b.setFixedSize(36, 26)
            b.setToolTip(tip)
            b.clicked.connect(lambda _c=False, n=nav: self.nav_triggered.emit(n))
            dpad.addWidget(b, r, c)

        top_cluster.addLayout(dpad, stretch=2)
        root.addLayout(top_cluster)

        # Scientific function grid
        sci_grid = QGridLayout()
        sci_grid.setSpacing(5)
        for r, row_defs in enumerate(SCI_ROWS):
            for c, kd in enumerate(row_defs):
                btn = self._make_key_button(kd)
                sci_grid.addWidget(btn, r, c)
        root.addLayout(sci_grid)

        # Numeric + main operator grid
        num_grid = QGridLayout()
        num_grid.setSpacing(5)
        for r, row_defs in enumerate(NUM_ROWS):
            for c, kd in enumerate(row_defs):
                btn = self._make_key_button(kd)
                num_grid.addWidget(btn, r, c)
        root.addLayout(num_grid)

    def _make_key_button(self, kd: KeyDef) -> QPushButton:
        btn = QPushButton(kd.label)
        btn.setObjectName(kd.style_id)
        tips = []
        if kd.shift_label:
            tips.append(f"SHIFT: {kd.shift_label}")
        if kd.alpha_label:
            tips.append(f"ALPHA: {kd.alpha_label}")
        if tips:
            btn.setToolTip(" | ".join(tips))
        btn.clicked.connect(lambda _checked=False, k=kd: self._on_key_clicked(k))
        self._key_buttons.append((btn, kd))
        return btn

    def _toggle_shift(self, checked: bool) -> None:
        self._shift = checked
        if checked and self._alpha:
            self._alpha = False
            self.alpha_btn.setChecked(False)
        self._refresh_labels()

    def _toggle_alpha(self, checked: bool) -> None:
        self._alpha = checked
        if checked and self._shift:
            self._shift = False
            self.shift_btn.setChecked(False)
        self._refresh_labels()

    def _refresh_labels(self) -> None:
        self.shift_btn.setProperty("checked", self._shift)
        self.alpha_btn.setProperty("checked", self._alpha)
        self.shift_btn.style().unpolish(self.shift_btn)
        self.shift_btn.style().polish(self.shift_btn)
        self.alpha_btn.style().unpolish(self.alpha_btn)
        self.alpha_btn.style().polish(self.alpha_btn)

        for btn, kd in self._key_buttons:
            if self._shift and kd.shift_label:
                btn.setText(kd.shift_label)
            elif self._alpha and kd.alpha_label:
                btn.setText(kd.alpha_label)
            else:
                btn.setText(kd.label)

    def _dispatch_payload(self, payload: str) -> None:
        if payload.startswith("tpl:"):
            self.template_triggered.emit(payload[4:])
        elif payload.startswith("act:"):
            self.action_triggered.emit(payload[4:])
        else:
            self.insert_char.emit(payload)

    def _on_key_clicked(self, kd: KeyDef) -> None:
        if self._shift and kd.shift_payload:
            self._dispatch_payload(kd.shift_payload)
            self._shift = False
            self.shift_btn.setChecked(False)
            self._refresh_labels()
            return
        if self._alpha and kd.alpha_payload:
            self._dispatch_payload(kd.alpha_payload)
            self._alpha = False
            self.alpha_btn.setChecked(False)
            self._refresh_labels()
            return
        self._dispatch_payload(kd.payload)

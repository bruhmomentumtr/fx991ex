"""Interactive Casio fx-991EX ClassWiz Scientific Keypad with SHIFT / ALPHA layers."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QPushButton, QVBoxLayout, QWidget


@dataclass(frozen=True)
class KeyDef:
    label: str
    insert: str
    shift_label: str = ""
    shift_insert: str = ""
    alpha_label: str = ""
    alpha_insert: str = ""
    style_id: str = "KeyFn"
    action: str = "insert"  # insert | del | ac | eval | sd | dms | eng | fact


SCI_ROWS: list[list[KeyDef]] = [
    [
        KeyDef("a/b", "()/()", "d/c", "()/()", "", "", "KeyFn"),
        KeyDef("√□", "sqrt(", "³√□", "cbrt(", "", "", "KeyFn"),
        KeyDef("x²", "^2", "x³", "^3", "", "", "KeyFn"),
        KeyDef("x^□", "^", "ⁿ√", "nroot(", "", "", "KeyFn"),
        KeyDef("log", "log(", "10^x", "10^(", "", "", "KeyFn"),
        KeyDef("ln", "ln(", "e^x", "exp(", "e", "e", "KeyFn"),
    ],
    [
        KeyDef("(-)", "-", "Abs", "abs(", "A", "A", "KeyFn"),
        KeyDef("° ′ ″", "°", "∠", "∠", "B", "B", "KeyFn"),
        KeyDef("x⁻¹", "^(-1)", "x!", "!", "C", "C", "KeyFn"),
        KeyDef("sin", "sin(", "sin⁻¹", "asin(", "D", "D", "KeyFn"),
        KeyDef("cos", "cos(", "cos⁻¹", "acos(", "E", "E", "KeyFn"),
        KeyDef("tan", "tan(", "tan⁻¹", "atan(", "F", "F", "KeyFn"),
    ],
    [
        KeyDef("(", "(", "%", "%", "x", "x", "KeyFn"),
        KeyDef(")", ")", ",", ",", "y", "y", "KeyFn"),
        KeyDef("d/dx", "diff ", "∫", "integrate ", "t", "t", "KeyFn"),
        KeyDef("∑", "sum ", "lim", "limit ", "k", "k", "KeyFn"),
        KeyDef("nCr", "nCr(", "nPr", "nPr(", "i", "i", "KeyFn"),
        KeyDef("SOLVE", "solve ", "factor", "factor ", "M", "M", "KeyFn"),
    ],
]

NUM_ROWS: list[list[KeyDef]] = [
    [
        KeyDef("7", "7", "Pol(", "Pol(", "", "", "KeyNum"),
        KeyDef("8", "8", "Rec(", "Rec(", "", "", "KeyNum"),
        KeyDef("9", "9", "∞", "oo", "", "", "KeyNum"),
        KeyDef("DEL", "", "INS", "", "", "", "KeyDanger", action="del"),
        KeyDef("AC", "", "CLR", "", "", "", "KeyDanger", action="ac"),
    ],
    [
        KeyDef("4", "4", "gcd(", "gcd(", "", "", "KeyNum"),
        KeyDef("5", "5", "lcm(", "lcm(", "", "", "KeyNum"),
        KeyDef("6", "6", "mod(", "mod(", "", "", "KeyNum"),
        KeyDef("×", "*", "nCr", "nCr(", "", "", "KeyOp"),
        KeyDef("÷", "/", "nPr", "nPr(", "", "", "KeyOp"),
    ],
    [
        KeyDef("1", "1", "Pol", "Pol(", "", "", "KeyNum"),
        KeyDef("2", "2", "conj", "conj(", "", "", "KeyNum"),
        KeyDef("3", "3", "arg", "arg(", "", "", "KeyNum"),
        KeyDef("+", "+", "plot ", "plot ", "", "", "KeyOp"),
        KeyDef("−", "-", "ode ", "ode ", "", "", "KeyOp"),
    ],
    [
        KeyDef("0", "0", "Ran#", "Ran#", "", "", "KeyNum"),
        KeyDef(".", ".", "RanInt", "RanInt(", "", "", "KeyNum"),
        KeyDef("×10ˣ", "*10^", "π", "pi", "e", "e", "KeyNum"),
        KeyDef("Ans", "Ans", "PreAns", "PreAns", "=", "=", "KeyFn"),
        KeyDef("=", "", "≈", "", "", "", "KeyEq", action="eval"),
    ],
]


class ClassWizKeypad(QWidget):
    """Authentic Casio fx-991EX interactive keypad emitting insert/action signals."""

    insert_text = Signal(str)
    action_triggered = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._shift = False
        self._alpha = False
        self._key_buttons: list[tuple[QPushButton, KeyDef]] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        # Modifier & quick-format row (SHIFT, ALPHA, S<=>D, ENG, FACT, x, π, i)
        mod_row = QHBoxLayout()
        mod_row.setSpacing(6)

        self.shift_btn = QPushButton("SHIFT")
        self.shift_btn.setObjectName("KeyShift")
        self.shift_btn.setCheckable(True)
        self.shift_btn.clicked.connect(self._toggle_shift)
        mod_row.addWidget(self.shift_btn)

        self.alpha_btn = QPushButton("ALPHA")
        self.alpha_btn.setObjectName("KeyAlpha")
        self.alpha_btn.setCheckable(True)
        self.alpha_btn.clicked.connect(self._toggle_alpha)
        mod_row.addWidget(self.alpha_btn)

        for label, act, tip in [
            ("S⇔D", "sd", "Toggle Exact / Decimal"),
            ("ENG", "eng", "Engineering notation"),
            ("FACT", "fact", "Prime factorization"),
            ("x / =", "ins:x", "Insert x (use = in equations)"),
        ]:
            btn = QPushButton(label)
            btn.setObjectName("KeyFn")
            btn.setToolTip(tip)
            if act.startswith("ins:"):
                token = act.split(":", 1)[1]
                btn.clicked.connect(lambda _c=False, t=token: self.insert_text.emit(t))
            else:
                btn.clicked.connect(lambda _c=False, a=act: self.action_triggered.emit(a))
            mod_row.addWidget(btn)

        root.addLayout(mod_row)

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
        num_grid.setSpacing(6)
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

    def _on_key_clicked(self, kd: KeyDef) -> None:
        if self._shift and kd.shift_insert:
            self.insert_text.emit(kd.shift_insert)
            self._shift = False
            self.shift_btn.setChecked(False)
            self._refresh_labels()
            return
        if self._alpha and kd.alpha_insert:
            self.insert_text.emit(kd.alpha_insert)
            self._alpha = False
            self.alpha_btn.setChecked(False)
            self._refresh_labels()
            return

        if kd.action == "insert":
            self.insert_text.emit(kd.insert)
        else:
            self.action_triggered.emit(kd.action)

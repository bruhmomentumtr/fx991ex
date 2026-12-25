"""Native Qt6 2D Natural Textbook Visual Math Editor (Casio V.P.A.M. / Photomath / MathQuill style).

Renders interactive 2D math templates (fractions, radicals, exponents, integrals, derivatives,
limits, sums, products, logs, matrices) directly via QPainter with clickable boxes,
Casio D-pad / keyboard navigation, auto-scaling parentheses, and blinking cursor.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import QApplication, QSizePolicy, QWidget

from ...core.math_ast import (
    BigOpNode,
    CharNode,
    DerivNode,
    FracNode,
    FuncNode,
    IntegralNode,
    LimitNode,
    LogBaseNode,
    MathDocument,
    MathNode,
    MathRow,
    MatrixNode,
    ParenNode,
    PowNode,
    SqrtNode,
    parse_latex_to_row,
)
from ..theme import get_palette


@dataclass
class _Metrics:
    width: float
    ascent: float
    descent: float

    @property
    def height(self) -> float:
        return self.ascent + self.descent


@dataclass
class _RowHitBox:
    row: MathRow
    rect: QRectF
    baseline: float
    caret_xs: list[float] = field(default_factory=list)
    depth: int = 0


_SPACED_OPS = {"+", "−", "-", "×", "÷", "=", "<", ">", "≤", "≥", "≠"}
_AUTO_FUNCS = {"sin", "cos", "tan", "cot", "asin", "acos", "atan", "ln", "log", "exp", "sqrt", "abs"}


class VisualMathEditor(QWidget):
    """Interactive 2D textbook math editor with click-to-edit boxes & Casio D-pad navigation."""

    changed = Signal()
    submitted = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.doc = MathDocument()
        self.base_font_size = 21.0
        self._placeholder = "Tıkla ve yaz ya da şablon seç: a/b, √□, ∫, d/dx, x² − 5x + 6 = 0..."
        self._cursor_visible = True
        self._hitboxes: list[_RowHitBox] = []
        self._scroll_x = 0.0

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.IBeamCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(104)
        self.setMaximumHeight(180)

        self._blink_timer = QTimer(self)
        self._blink_timer.setInterval(530)
        self._blink_timer.timeout.connect(self._toggle_blink)
        self._blink_timer.start()

    def set_placeholder(self, text: str) -> None:
        self._placeholder = text
        self.update()

    def _toggle_blink(self) -> None:
        if self.hasFocus():
            self._cursor_visible = not self._cursor_visible
            self.update()
        elif self._cursor_visible:
            self._cursor_visible = False
            self.update()

    def _reset_blink(self) -> None:
        self._cursor_visible = True
        self._blink_timer.start()

    def _notify_changed(self) -> None:
        self._reset_blink()
        self._fit_height()
        self.update()
        self.changed.emit()

    def _fit_height(self) -> None:
        m = self._measure_row(self.doc.root, self.base_font_size)
        needed = int(max(104, min(176, m.height + 36)))
        if abs(self.minimumHeight() - needed) > 6:
            self.setMinimumHeight(needed)
            self.updateGeometry()

    # --- Public editing API (connected to Casio Keypad & Photomath Template Bar) ---
    def clear(self) -> None:
        self.doc.clear()
        self._scroll_x = 0.0
        self._notify_changed()

    def set_from_latex(self, latex: str) -> None:
        root = parse_latex_to_row(latex)
        self.doc = MathDocument(root)
        # Put cursor in first empty slot if any, else at end
        for r in self.doc.root.all_rows_preorder():
            if r.is_empty():
                self.doc.cursor_row = r
                self.doc.cursor_idx = 0
                break
        self._scroll_x = 0.0
        self._notify_changed()

    def to_latex(self) -> str:
        return self.doc.to_latex()

    def to_query(self) -> str:
        return self.doc.to_query()

    def insert_char(self, ch: str) -> None:
        self.doc.insert_char(ch)
        self._try_auto_collapse_word()
        self._notify_changed()

    def insert_template(self, kind: str) -> None:
        if kind == "frac":
            self.doc.insert_fraction_from_left()
        elif kind == "frac_empty":
            self.doc.insert_fraction_empty()
        elif kind == "sqrt":
            self.doc.insert_sqrt(with_index=False)
        elif kind == "cbrt":
            self.doc.insert_sqrt(with_index=True, default_index="3")
        elif kind == "nroot":
            self.doc.insert_sqrt(with_index=True, default_index="")
        elif kind == "sq":
            self.doc.insert_power("2")
        elif kind == "cube":
            self.doc.insert_power("3")
        elif kind == "inv":
            self.doc.insert_power("−1")
        elif kind == "pow":
            self.doc.insert_power("")
        elif kind == "pow10":
            self.doc.insert_text_chars("10")
            self.doc.insert_power("")
        elif kind == "exp_e":
            self.doc.insert_char("e")
            self.doc.insert_power("")
        elif kind == "parens":
            self.doc.insert_parens("(", ")")
        elif kind == "abs":
            self.doc.insert_parens("|", "|")
        elif kind == "log_base":
            self.doc.insert_log_base()
        elif kind == "deriv":
            self.doc.insert_derivative()
        elif kind == "int_def":
            self.doc.insert_integral(definite=True)
        elif kind == "int_indef":
            self.doc.insert_integral(definite=False)
        elif kind == "limit":
            self.doc.insert_limit()
        elif kind == "sum":
            self.doc.insert_big_op("sum")
        elif kind == "prod":
            self.doc.insert_big_op("prod")
        elif kind == "mat2":
            self.doc.insert_matrix(2, 2)
        elif kind == "mat3":
            self.doc.insert_matrix(3, 3)
        elif kind.startswith("fn:"):
            self.doc.insert_func(kind.split(":", 1)[1])
        elif kind.startswith("text:"):
            self.doc.insert_text_chars(kind.split(":", 1)[1])
        self.setFocus()
        self._notify_changed()

    def navigate(self, direction: str) -> None:
        if direction == "left":
            self.doc.move_left()
        elif direction == "right":
            self.doc.move_right()
        elif direction == "up":
            self.doc.move_up()
        elif direction == "down":
            self.doc.move_down()
        elif direction == "tab":
            self.doc.move_next_slot()
        elif direction == "backspace":
            self.doc.backspace()
        elif direction == "delete":
            self.doc.delete_forward()
        self.setFocus()
        self._notify_changed()

    def _try_auto_collapse_word(self) -> None:
        """Turn typed 'pi' -> π, or 'sin(' -> FuncNode('sin', □) automatically!"""
        row = self.doc.cursor_row
        idx = self.doc.cursor_idx
        # Check 'pi' -> 'π'
        if idx >= 2:
            a, b = row.items[idx - 2], row.items[idx - 1]
            if isinstance(a, CharNode) and isinstance(b, CharNode) and (a.ch + b.ch) == "pi":
                row.pop(idx - 1)
                row.pop(idx - 2)
                row.insert(idx - 2, CharNode("π"))
                self.doc.cursor_idx -= 1
                return
        # Check 'oo' -> '∞'
        if idx >= 2:
            a, b = row.items[idx - 2], row.items[idx - 1]
            if isinstance(a, CharNode) and isinstance(b, CharNode) and (a.ch + b.ch) == "oo":
                row.pop(idx - 1)
                row.pop(idx - 2)
                row.insert(idx - 2, CharNode("∞"))
                self.doc.cursor_idx -= 1
                return

    def _try_collapse_func_on_paren(self) -> bool:
        """If user just typed 'sin' then '(', convert into FuncNode('sin', □)."""
        row = self.doc.cursor_row
        idx = self.doc.cursor_idx
        letters: list[str] = []
        scan = idx - 1
        while scan >= 0 and isinstance(row.items[scan], CharNode) and row.items[scan].ch.isalpha():
            letters.insert(0, row.items[scan].ch)
            scan -= 1
        word = "".join(letters)
        if word in _AUTO_FUNCS:
            for _ in range(len(word)):
                row.pop(idx - 1)
                idx -= 1
            self.doc.cursor_idx = idx
            if word == "sqrt":
                self.doc.insert_sqrt(with_index=False)
            elif word == "abs":
                self.doc.insert_parens("|", "|")
            else:
                self.doc.insert_func(word)
            return True
        return False

    # --- Fonts ---
    @staticmethod
    def _font(size: float, italic: bool = False, bold: bool = False, serif: bool = True) -> QFont:
        family = "DejaVu Serif" if serif else "Inter"
        f = QFont(family)
        f.setPointSizeF(max(9.0, size))
        f.setItalic(italic)
        f.setBold(bold)
        return f

    # --- Measurement Pass ---
    def _measure_row(self, row: MathRow, size: float) -> _Metrics:
        fm = QFontMetricsF(self._font(size))
        if row.is_empty():
            box_w = max(16.0, size * 0.85)
            return _Metrics(box_w, fm.ascent() * 0.92, fm.descent() * 0.92)
        total_w = 0.0
        max_asc = fm.ascent() * 0.85
        max_desc = fm.descent() * 0.85
        for node in row.items:
            nm = self._measure_node(node, size)
            total_w += nm.width
            max_asc = max(max_asc, nm.ascent)
            max_desc = max(max_desc, nm.descent)
        return _Metrics(total_w, max_asc, max_desc)

    def _measure_node(self, node: MathNode, size: float) -> _Metrics:
        if isinstance(node, CharNode):
            is_var = node.ch.isalpha() and node.ch not in ("d",)
            fm = QFontMetricsF(self._font(size, italic=is_var))
            pad = size * 0.28 if node.ch in _SPACED_OPS else 0.0
            w = fm.horizontalAdvance(node.ch) + pad * 2
            return _Metrics(w, fm.ascent(), fm.descent())

        if isinstance(node, FracNode):
            sub_sz = max(11.0, size * 0.82)
            nm = self._measure_row(node.num, sub_sz)
            dm = self._measure_row(node.den, sub_sz)
            bar_w = max(nm.width, dm.width) + 14.0
            axis = size * 0.32
            gap = 4.5
            return _Metrics(bar_w + 6.0, axis + gap + nm.height, max(0.0, dm.height + gap - axis))

        if isinstance(node, SqrtNode):
            bm = self._measure_row(node.body, size)
            hook_w = size * 0.72
            idx_w = 0.0
            idx_asc = 0.0
            if node.index is not None:
                im = self._measure_row(node.index, max(9.5, size * 0.56))
                idx_w = max(0.0, im.width - hook_w * 0.25)
                idx_asc = im.height + size * 0.25
            return _Metrics(idx_w + hook_w + bm.width + 8.0, max(bm.ascent + 7.0, idx_asc), bm.descent + 2.0)

        if isinstance(node, PowNode):
            em = self._measure_row(node.exp, max(10.0, size * 0.66))
            lift = size * 0.52
            return _Metrics(em.width + 3.0, lift + em.ascent, max(0.0, em.descent - lift))

        if isinstance(node, ParenNode):
            bm = self._measure_row(node.body, size)
            pw = max(7.0, size * 0.34)
            return _Metrics(pw * 2 + bm.width + 4.0, bm.ascent + 2.0, bm.descent + 2.0)

        if isinstance(node, FuncNode):
            label = {"asin": "sin⁻¹", "acos": "cos⁻¹", "atan": "tan⁻¹"}.get(node.name, node.name)
            fm = QFontMetricsF(self._font(size, italic=False))
            nw = fm.horizontalAdvance(label) + 3.0
            bm = self._measure_row(node.arg, size)
            pw = max(7.0, size * 0.34)
            return _Metrics(nw + pw * 2 + bm.width + 4.0, max(fm.ascent(), bm.ascent + 2.0), max(fm.descent(), bm.descent + 2.0))

        if isinstance(node, LogBaseNode):
            fm = QFontMetricsF(self._font(size, italic=False))
            nw = fm.horizontalAdvance("log")
            base_m = self._measure_row(node.base, max(10.0, size * 0.62))
            arg_m = self._measure_row(node.arg, size)
            pw = max(7.0, size * 0.34)
            sub_drop = size * 0.35
            return _Metrics(
                nw + base_m.width + 3.0 + pw * 2 + arg_m.width + 4.0,
                max(fm.ascent(), arg_m.ascent + 2.0),
                max(fm.descent(), sub_drop + base_m.descent, arg_m.descent + 2.0),
            )

        if isinstance(node, DerivNode):
            sub_sz = max(11.0, size * 0.78)
            fm_s = QFontMetricsF(self._font(sub_sz, italic=False))
            vm = self._measure_row(node.var, sub_sz)
            d_w = fm_s.horizontalAdvance("d")
            bar_w = max(d_w, d_w + vm.width) + 12.0
            axis = size * 0.32
            bm = self._measure_row(node.body, size)
            pw = max(7.0, size * 0.34)
            asc = max(axis + 4.0 + fm_s.ascent() + fm_s.descent(), bm.ascent + 2.0)
            desc = max(max(fm_s.height(), vm.height) + 4.0 - axis, bm.descent + 2.0)
            return _Metrics(bar_w + 6.0 + pw * 2 + bm.width + 6.0, asc, desc)

        if isinstance(node, IntegralNode):
            int_w = size * 0.78
            int_asc = size * 1.15
            int_desc = size * 0.65
            bounds_w = 0.0
            if node.lower is not None and node.upper is not None:
                bsz = max(9.5, size * 0.60)
                lm = self._measure_row(node.lower, bsz)
                um = self._measure_row(node.upper, bsz)
                bounds_w = max(lm.width, um.width) + 4.0
                int_asc = max(int_asc, size * 0.75 + um.height)
                int_desc = max(int_desc, size * 0.35 + lm.height)
            bm = self._measure_row(node.body, size)
            fm = QFontMetricsF(self._font(size, italic=False))
            vm = self._measure_row(node.var, size)
            dw = fm.horizontalAdvance(" d") + 2.0
            return _Metrics(
                int_w + bounds_w + 6.0 + bm.width + dw + vm.width + 4.0,
                max(int_asc, bm.ascent),
                max(int_desc, bm.descent),
            )

        if isinstance(node, LimitNode):
            fm = QFontMetricsF(self._font(size, italic=False))
            lim_w = fm.horizontalAdvance("lim")
            sub_sz = max(9.5, size * 0.62)
            fm_s = QFontMetricsF(self._font(sub_sz, italic=False))
            vm = self._measure_row(node.var, sub_sz)
            pm = self._measure_row(node.point, sub_sz)
            arr_w = fm_s.horizontalAdvance(" → ")
            sub_w = vm.width + arr_w + pm.width
            head_w = max(lim_w, sub_w) + 8.0
            bm = self._measure_row(node.body, size)
            sub_h = max(vm.height, pm.height)
            return _Metrics(head_w + bm.width + 6.0, max(fm.ascent(), bm.ascent), max(fm.descent() + sub_h + 2.0, bm.descent))

        if isinstance(node, BigOpNode):
            op_sz = size * 1.45
            fm_op = QFontMetricsF(self._font(op_sz, italic=False))
            op_w = fm_op.horizontalAdvance("∑")
            sub_sz = max(9.5, size * 0.58)
            fm_s = QFontMetricsF(self._font(sub_sz, italic=False))
            vm = self._measure_row(node.var, sub_sz)
            lm = self._measure_row(node.lower, sub_sz)
            um = self._measure_row(node.upper, sub_sz)
            bot_w = vm.width + fm_s.horizontalAdvance("=") + lm.width
            head_w = max(op_w, bot_w, um.width) + 10.0
            bm = self._measure_row(node.body, size)
            asc = max(fm_op.ascent() * 0.72 + um.height + 3.0, bm.ascent)
            desc = max(fm_op.descent() + max(vm.height, lm.height) + 4.0, bm.descent)
            return _Metrics(head_w + bm.width + 6.0, asc, desc)

        if isinstance(node, MatrixNode):
            cell_sz = max(11.0, size * 0.80)
            col_ws = [0.0] * node.n_cols
            row_hs = []
            for r in range(node.n_rows):
                max_h = cell_sz * 1.25
                for c in range(node.n_cols):
                    cm = self._measure_row(node.cells[r][c], cell_sz)
                    col_ws[c] = max(col_ws[c], cm.width + 10.0)
                    max_h = max(max_h, cm.height + 6.0)
                row_hs.append(max_h)
            total_w = sum(col_ws) + 22.0
            total_h = sum(row_hs) + 8.0
            axis = size * 0.32
            return _Metrics(total_w, total_h / 2.0 + axis, total_h / 2.0 - axis)

        return _Metrics(10.0, size, size * 0.3)

    # --- Drawing Pass (records hitboxes for exact mouse clicking) ---
    def paintEvent(self, _event) -> None:  # type: ignore[override]
        p = get_palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        # Draw editor container card
        rect = QRectF(1.5, 1.5, self.width() - 3.0, self.height() - 3.0)
        painter.setBrush(QColor(p.surface))
        border_col = QColor(p.accent) if self.hasFocus() else QColor(p.border)
        painter.setPen(QPen(border_col, 2.0 if self.hasFocus() else 1.4))
        painter.drawRoundedRect(rect, 14.0, 14.0)

        self._hitboxes = []

        # Empty placeholder
        if self.doc.is_empty():
            # Still record root hitbox so clicking focuses and shows caret
            fm = QFontMetricsF(self._font(self.base_font_size))
            baseline = self.height() / 2.0 + fm.ascent() * 0.35
            x0 = 20.0
            self._hitboxes.append(_RowHitBox(self.doc.root, rect, baseline, [x0], depth=0))

            if self.hasFocus() and self._cursor_visible:
                self._draw_caret(painter, x0, baseline - fm.ascent() * 0.9, baseline + fm.descent() * 0.8)

            painter.setFont(self._font(13.0, italic=False, serif=False))
            painter.setPen(QColor(p.text_muted))
            painter.drawText(QRectF(28.0, 0.0, self.width() - 40.0, self.height()), Qt.AlignmentFlag.AlignVCenter, self._placeholder)
            painter.end()
            return

        # Clip inside rounded frame
        clip_path = QPainterPath()
        clip_path.addRoundedRect(rect.adjusted(6, 4, -6, -4), 10.0, 10.0)
        painter.setClipPath(clip_path)

        root_m = self._measure_row(self.doc.root, self.base_font_size)
        baseline = (self.height() + root_m.ascent - root_m.descent) / 2.0
        start_x = 18.0 - self._scroll_x

        self._draw_row(painter, self.doc.root, start_x, baseline, self.base_font_size, depth=0)

        # Auto-keep active caret visible horizontally
        for hb in self._hitboxes:
            if hb.row is self.doc.cursor_row:
                ci = max(0, min(self.doc.cursor_idx, len(hb.caret_xs) - 1))
                cx = hb.caret_xs[ci]
                if cx > self.width() - 32:
                    self._scroll_x += cx - (self.width() - 48)
                    self.update()
                elif cx < 20 and self._scroll_x > 0:
                    self._scroll_x = max(0.0, self._scroll_x - (36 - cx))
                    self.update()
                break

        painter.end()

    def _draw_caret(self, painter: QPainter, x: float, y_top: float, y_bot: float) -> None:
        p = get_palette()
        painter.save()
        painter.setPen(QPen(QColor(p.accent), 2.2))
        painter.drawLine(QPointF(x, y_top), QPointF(x, y_bot))
        painter.restore()

    def _draw_row(self, painter: QPainter, row: MathRow, x: float, baseline: float, size: float, depth: int) -> None:
        p = get_palette()
        rm = self._measure_row(row, size)
        is_active = row is self.doc.cursor_row
        rect = QRectF(x - 2.0, baseline - rm.ascent - 2.0, rm.width + 4.0, rm.height + 4.0)

        # Highlight empty slot box (Casio/Photomath dotted □ box!)
        if row.is_empty():
            box_rect = QRectF(x + 1.0, baseline - rm.ascent + 2.0, rm.width - 2.0, rm.height - 4.0)
            painter.save()
            if is_active:
                fill = QColor(p.accent)
                fill.setAlpha(45)
                painter.setBrush(fill)
                painter.setPen(QPen(QColor(p.accent), 1.5, Qt.PenStyle.SolidLine))
            else:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(QColor(p.text_muted), 1.2, Qt.PenStyle.DashLine))
            painter.drawRoundedRect(box_rect, 4.0, 4.0)
            painter.restore()
            cx = x + rm.width / 2.0
            self._hitboxes.append(_RowHitBox(row, rect, baseline, [cx], depth=depth))
            if is_active and self.hasFocus() and self._cursor_visible:
                self._draw_caret(painter, cx, box_rect.top() + 3.0, box_rect.bottom() - 3.0)
            return

        # Subtle glow around active non-root slot
        if is_active and depth > 0:
            painter.save()
            glow = QColor(p.accent)
            glow.setAlpha(20)
            painter.setBrush(glow)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(rect, 4.0, 4.0)
            painter.restore()

        caret_xs: list[float] = [x]
        cur_x = x
        for node in row.items:
            nm = self._measure_node(node, size)
            self._draw_node(painter, node, cur_x, baseline, size, nm, depth + 1)
            cur_x += nm.width
            caret_xs.append(cur_x)

        self._hitboxes.append(_RowHitBox(row, rect, baseline, caret_xs, depth=depth))

        if is_active and self.hasFocus() and self._cursor_visible:
            ci = max(0, min(self.doc.cursor_idx, len(caret_xs) - 1))
            cx = caret_xs[ci]
            fm = QFontMetricsF(self._font(size))
            self._draw_caret(painter, cx, baseline - fm.ascent() * 0.92, baseline + fm.descent() * 0.85)

    def _draw_paren(self, painter: QPainter, x: float, y_top: float, y_bot: float, ch: str, color: QColor) -> None:
        painter.save()
        painter.setPen(QPen(color, 1.7))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        w = 6.0
        if ch == "|":
            painter.drawLine(QPointF(x + 3.0, y_top), QPointF(x + 3.0, y_bot))
        elif ch == "(":
            path = QPainterPath()
            path.moveTo(x + w, y_top)
            path.quadTo(x - 1.0, (y_top + y_bot) / 2.0, x + w, y_bot)
            painter.drawPath(path)
        elif ch == ")":
            path = QPainterPath()
            path.moveTo(x, y_top)
            path.quadTo(x + w + 1.0, (y_top + y_bot) / 2.0, x, y_bot)
            painter.drawPath(path)
        elif ch == "[":
            painter.drawLine(QPointF(x + w, y_top), QPointF(x + 1.5, y_top))
            painter.drawLine(QPointF(x + 1.5, y_top), QPointF(x + 1.5, y_bot))
            painter.drawLine(QPointF(x + 1.5, y_bot), QPointF(x + w, y_bot))
        elif ch == "]":
            painter.drawLine(QPointF(x, y_top), QPointF(x + w - 1.5, y_top))
            painter.drawLine(QPointF(x + w - 1.5, y_top), QPointF(x + w - 1.5, y_bot))
            painter.drawLine(QPointF(x + w - 1.5, y_bot), QPointF(x, y_bot))
        painter.restore()

    def _draw_node(self, painter: QPainter, node: MathNode, x: float, baseline: float, size: float, m: _Metrics, depth: int) -> None:
        p = get_palette()
        ink = QColor(p.text)
        accent = QColor(p.accent)

        if isinstance(node, CharNode):
            is_var = node.ch.isalpha() and node.ch not in ("d",)
            painter.setFont(self._font(size, italic=is_var))
            painter.setPen(accent if node.ch in ("=", "≤", "≥", "<", ">") else ink)
            pad = size * 0.28 if node.ch in _SPACED_OPS else 0.0
            painter.drawText(QPointF(x + pad, baseline), node.ch)
            return

        if isinstance(node, FracNode):
            sub_sz = max(11.0, size * 0.82)
            nm = self._measure_row(node.num, sub_sz)
            dm = self._measure_row(node.den, sub_sz)
            bar_w = m.width - 6.0
            bar_x = x + 3.0
            bar_y = baseline - size * 0.32
            painter.setPen(QPen(ink, 1.7))
            painter.drawLine(QPointF(bar_x, bar_y), QPointF(bar_x + bar_w, bar_y))

            num_x = bar_x + (bar_w - nm.width) / 2.0
            num_base = bar_y - 4.5 - nm.descent
            self._draw_row(painter, node.num, num_x, num_base, sub_sz, depth)

            den_x = bar_x + (bar_w - dm.width) / 2.0
            den_base = bar_y + 4.5 + dm.ascent
            self._draw_row(painter, node.den, den_x, den_base, sub_sz, depth)
            return

        if isinstance(node, SqrtNode):
            bm = self._measure_row(node.body, size)
            hook_w = size * 0.72
            idx_w = 0.0
            if node.index is not None:
                isz = max(9.5, size * 0.56)
                im = self._measure_row(node.index, isz)
                idx_w = max(0.0, im.width - hook_w * 0.25)
                self._draw_row(painter, node.index, x + 1.0, baseline - size * 0.45, isz, depth)

            rx = x + idx_w
            top_y = baseline - bm.ascent - 4.5
            bot_y = baseline + bm.descent
            mid_y = baseline - size * 0.18
            path = QPainterPath()
            path.moveTo(rx + 1.0, mid_y)
            path.lineTo(rx + hook_w * 0.26, mid_y - 2.0)
            path.lineTo(rx + hook_w * 0.56, bot_y)
            path.lineTo(rx + hook_w, top_y)
            path.lineTo(rx + hook_w + bm.width + 5.0, top_y)
            painter.save()
            painter.setPen(QPen(ink, 1.8))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)
            painter.restore()
            self._draw_row(painter, node.body, rx + hook_w + 2.0, baseline, size, depth)
            return

        if isinstance(node, PowNode):
            esz = max(10.0, size * 0.66)
            lift = size * 0.52
            self._draw_row(painter, node.exp, x + 1.0, baseline - lift, esz, depth)
            return

        if isinstance(node, ParenNode):
            bm = self._measure_row(node.body, size)
            pw = max(7.0, size * 0.34)
            y_top = baseline - bm.ascent - 1.0
            y_bot = baseline + bm.descent + 1.0
            self._draw_paren(painter, x + 1.0, y_top, y_bot, node.left, ink)
            self._draw_row(painter, node.body, x + pw + 2.0, baseline, size, depth)
            self._draw_paren(painter, x + pw + bm.width + 3.0, y_top, y_bot, node.right, ink)
            return

        if isinstance(node, FuncNode):
            label = {"asin": "sin⁻¹", "acos": "cos⁻¹", "atan": "tan⁻¹"}.get(node.name, node.name)
            f = self._font(size, italic=False)
            fm = QFontMetricsF(f)
            painter.setFont(f)
            painter.setPen(ink)
            painter.drawText(QPointF(x, baseline), label)
            nw = fm.horizontalAdvance(label) + 3.0
            bm = self._measure_row(node.arg, size)
            pw = max(7.0, size * 0.34)
            y_top = baseline - bm.ascent - 1.0
            y_bot = baseline + bm.descent + 1.0
            self._draw_paren(painter, x + nw + 1.0, y_top, y_bot, "(", ink)
            self._draw_row(painter, node.arg, x + nw + pw + 2.0, baseline, size, depth)
            self._draw_paren(painter, x + nw + pw + bm.width + 3.0, y_top, y_bot, ")", ink)
            return

        if isinstance(node, LogBaseNode):
            f = self._font(size, italic=False)
            fm = QFontMetricsF(f)
            painter.setFont(f)
            painter.setPen(ink)
            painter.drawText(QPointF(x, baseline), "log")
            nw = fm.horizontalAdvance("log")
            bsz = max(10.0, size * 0.62)
            base_m = self._measure_row(node.base, bsz)
            self._draw_row(painter, node.base, x + nw + 1.0, baseline + size * 0.35, bsz, depth)
            ax = x + nw + base_m.width + 3.0
            am = self._measure_row(node.arg, size)
            pw = max(7.0, size * 0.34)
            y_top = baseline - am.ascent - 1.0
            y_bot = baseline + am.descent + 1.0
            self._draw_paren(painter, ax + 1.0, y_top, y_bot, "(", ink)
            self._draw_row(painter, node.arg, ax + pw + 2.0, baseline, size, depth)
            self._draw_paren(painter, ax + pw + am.width + 3.0, y_top, y_bot, ")", ink)
            return

        if isinstance(node, DerivNode):
            sub_sz = max(11.0, size * 0.78)
            f_s = self._font(sub_sz, italic=False)
            fm_s = QFontMetricsF(f_s)
            vm = self._measure_row(node.var, sub_sz)
            d_w = fm_s.horizontalAdvance("d")
            bar_w = max(d_w, d_w + vm.width) + 12.0
            bar_y = baseline - size * 0.32
            painter.setPen(QPen(accent, 1.7))
            painter.drawLine(QPointF(x + 2.0, bar_y), QPointF(x + 2.0 + bar_w, bar_y))

            painter.setFont(f_s)
            painter.setPen(ink)
            painter.drawText(QPointF(x + 2.0 + (bar_w - d_w) / 2.0, bar_y - 4.0 - fm_s.descent()), "d")
            den_x = x + 2.0 + (bar_w - (d_w + vm.width)) / 2.0
            den_base = bar_y + 4.0 + max(fm_s.ascent(), vm.ascent)
            painter.drawText(QPointF(den_x, den_base), "d")
            self._draw_row(painter, node.var, den_x + d_w, den_base, sub_sz, depth)

            bx = x + bar_w + 6.0
            bm = self._measure_row(node.body, size)
            pw = max(7.0, size * 0.34)
            y_top = baseline - bm.ascent - 1.0
            y_bot = baseline + bm.descent + 1.0
            self._draw_paren(painter, bx + 1.0, y_top, y_bot, "(", ink)
            self._draw_row(painter, node.body, bx + pw + 2.0, baseline, size, depth)
            self._draw_paren(painter, bx + pw + bm.width + 3.0, y_top, y_bot, ")", ink)
            return

        if isinstance(node, IntegralNode):
            # Draw graceful tall integral symbol
            int_w = size * 0.78
            f_int = self._font(size * 1.95, italic=False)
            painter.setFont(f_int)
            painter.setPen(accent)
            painter.drawText(QPointF(x, baseline + size * 0.32), "∫")

            bounds_w = 0.0
            if node.lower is not None and node.upper is not None:
                bsz = max(9.5, size * 0.60)
                lm = self._measure_row(node.lower, bsz)
                um = self._measure_row(node.upper, bsz)
                bounds_w = max(lm.width, um.width) + 4.0
                self._draw_row(painter, node.upper, x + int_w * 0.85, baseline - size * 0.75, bsz, depth)
                self._draw_row(painter, node.lower, x + int_w * 0.75, baseline + size * 0.58, bsz, depth)

            bx = x + int_w + bounds_w + 4.0
            bm = self._measure_row(node.body, size)
            self._draw_row(painter, node.body, bx, baseline, size, depth)

            f = self._font(size, italic=False)
            fm = QFontMetricsF(f)
            painter.setFont(f)
            painter.setPen(ink)
            dx_pos = bx + bm.width + 2.0
            painter.drawText(QPointF(dx_pos, baseline), " d")
            self._draw_row(painter, node.var, dx_pos + fm.horizontalAdvance(" d"), baseline, size, depth)
            return

        if isinstance(node, LimitNode):
            f = self._font(size, italic=False)
            fm = QFontMetricsF(f)
            lim_w = fm.horizontalAdvance("lim")
            sub_sz = max(9.5, size * 0.62)
            f_s = self._font(sub_sz, italic=False)
            fm_s = QFontMetricsF(f_s)
            vm = self._measure_row(node.var, sub_sz)
            pm = self._measure_row(node.point, sub_sz)
            arr_w = fm_s.horizontalAdvance(" → ")
            sub_w = vm.width + arr_w + pm.width
            head_w = max(lim_w, sub_w) + 8.0

            painter.setFont(f)
            painter.setPen(accent)
            painter.drawText(QPointF(x + (head_w - lim_w) / 2.0, baseline), "lim")

            sub_x = x + (head_w - sub_w) / 2.0
            sub_base = baseline + fm.descent() + max(vm.ascent, pm.ascent) + 1.0
            self._draw_row(painter, node.var, sub_x, sub_base, sub_sz, depth)
            painter.setFont(f_s)
            painter.setPen(ink)
            painter.drawText(QPointF(sub_x + vm.width, sub_base), " → ")
            self._draw_row(painter, node.point, sub_x + vm.width + arr_w, sub_base, sub_sz, depth)

            self._draw_row(painter, node.body, x + head_w + 4.0, baseline, size, depth)
            return

        if isinstance(node, BigOpNode):
            op_ch = "∑" if node.op == "sum" else "∏"
            f_op = self._font(size * 1.45, italic=False)
            fm_op = QFontMetricsF(f_op)
            op_w = fm_op.horizontalAdvance(op_ch)
            sub_sz = max(9.5, size * 0.58)
            f_s = self._font(sub_sz, italic=False)
            fm_s = QFontMetricsF(f_s)
            vm = self._measure_row(node.var, sub_sz)
            lm = self._measure_row(node.lower, sub_sz)
            um = self._measure_row(node.upper, sub_sz)
            eq_w = fm_s.horizontalAdvance("=")
            bot_w = vm.width + eq_w + lm.width
            head_w = max(op_w, bot_w, um.width) + 10.0

            painter.setFont(f_op)
            painter.setPen(accent)
            painter.drawText(QPointF(x + (head_w - op_w) / 2.0, baseline + size * 0.14), op_ch)

            # Upper limit
            self._draw_row(painter, node.upper, x + (head_w - um.width) / 2.0, baseline - fm_op.ascent() * 0.66 - um.descent, sub_sz, depth)
            # Lower limit: var = lower
            bx_lo = x + (head_w - bot_w) / 2.0
            bot_base = baseline + fm_op.descent() + max(vm.ascent, lm.ascent) + 3.0
            self._draw_row(painter, node.var, bx_lo, bot_base, sub_sz, depth)
            painter.setFont(f_s)
            painter.setPen(ink)
            painter.drawText(QPointF(bx_lo + vm.width, bot_base), "=")
            self._draw_row(painter, node.lower, bx_lo + vm.width + eq_w, bot_base, sub_sz, depth)

            self._draw_row(painter, node.body, x + head_w + 4.0, baseline, size, depth)
            return

        if isinstance(node, MatrixNode):
            cell_sz = max(11.0, size * 0.80)
            col_ws = [0.0] * node.n_cols
            row_ms: list[list[_Metrics]] = []
            row_hs = []
            for r in range(node.n_rows):
                rms = []
                max_h = cell_sz * 1.25
                for c in range(node.n_cols):
                    cm = self._measure_row(node.cells[r][c], cell_sz)
                    rms.append(cm)
                    col_ws[c] = max(col_ws[c], cm.width + 10.0)
                    max_h = max(max_h, cm.height + 6.0)
                row_ms.append(rms)
                row_hs.append(max_h)

            y_top = baseline - m.ascent + 2.0
            y_bot = baseline + m.descent - 2.0
            self._draw_paren(painter, x + 2.0, y_top, y_bot, "[", accent)
            self._draw_paren(painter, x + m.width - 8.0, y_top, y_bot, "]", accent)

            cy = y_top + 4.0
            for r in range(node.n_rows):
                cx = x + 11.0
                rh = row_hs[r]
                for c in range(node.n_cols):
                    cm = row_ms[r][c]
                    cell_x = cx + (col_ws[c] - cm.width) / 2.0
                    cell_base = cy + (rh + cm.ascent - cm.descent) / 2.0
                    self._draw_row(painter, node.cells[r][c], cell_x, cell_base, cell_sz, depth)
                    cx += col_ws[c]
                cy += rh
            return

    # --- Mouse & Keyboard Events ---
    def mousePressEvent(self, event: QMouseEvent) -> None:
        self.setFocus()
        pt = event.position()
        # Pick the deepest hitbox containing the click point
        matches = [hb for hb in self._hitboxes if hb.rect.contains(pt)]
        if matches:
            target = max(matches, key=lambda h: h.depth)
        elif self._hitboxes:
            # Nearest hitbox by center distance
            target = min(
                self._hitboxes,
                key=lambda h: (h.rect.center().x() - pt.x()) ** 2 + (h.rect.center().y() - pt.y()) ** 2,
            )
        else:
            return

        self.doc.cursor_row = target.row
        if target.caret_xs:
            best_idx = min(range(len(target.caret_xs)), key=lambda i: abs(target.caret_xs[i] - pt.x()))
            self.doc.cursor_idx = best_idx
        else:
            self.doc.cursor_idx = 0
        self._reset_blink()
        self.update()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        key = event.key()
        mods = event.modifiers()

        # Copy LaTeX (Ctrl+C) / Paste LaTeX or math (Ctrl+V)
        if mods & Qt.KeyboardModifier.ControlModifier:
            if key == Qt.Key.Key_C:
                cb = QApplication.clipboard()
                if cb is not None:
                    cb.setText(self.to_latex())
                return
            if key == Qt.Key.Key_V:
                cb = QApplication.clipboard()
                if cb is not None and cb.text().strip():
                    self.set_from_latex(cb.text().strip())
                return
            if key == Qt.Key.Key_L:
                self.clear()
                return

        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.submitted.emit()
            return
        if key == Qt.Key.Key_Left:
            self.doc.move_left()
            self._notify_changed()
            return
        if key == Qt.Key.Key_Right:
            self.doc.move_right()
            self._notify_changed()
            return
        if key == Qt.Key.Key_Up:
            self.doc.move_up()
            self._notify_changed()
            return
        if key == Qt.Key.Key_Down:
            self.doc.move_down()
            self._notify_changed()
            return
        if key == Qt.Key.Key_Tab:
            self.doc.move_next_slot()
            self._notify_changed()
            return
        if key == Qt.Key.Key_Home:
            self.doc.move_home()
            self._notify_changed()
            return
        if key == Qt.Key.Key_End:
            self.doc.move_end()
            self._notify_changed()
            return
        if key == Qt.Key.Key_Backspace:
            self.doc.backspace()
            self._notify_changed()
            return
        if key == Qt.Key.Key_Delete:
            self.doc.delete_forward()
            self._notify_changed()
            return
        if key == Qt.Key.Key_Escape:
            self.clear()
            return

        txt = event.text()
        if txt and txt.isprintable():
            if txt == "(" and self._try_collapse_func_on_paren():
                self._notify_changed()
                return
            self.insert_char(txt)
            return

        super().keyPressEvent(event)

    def focusInEvent(self, event) -> None:  # type: ignore[override]
        self._reset_blink()
        self.update()
        super().focusInEvent(event)

    def focusOutEvent(self, event) -> None:  # type: ignore[override]
        self._cursor_visible = False
        self.update()
        super().focusOutEvent(event)

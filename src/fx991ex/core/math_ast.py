"""2D Natural Textbook Math AST (Casio V.P.A.M. / Photomath / MathQuill box model).

Pure-Python, UI-independent tree representation of editable 2D mathematical expressions.
Supports cursor navigation across nested slots (numerator/denominator, bounds, roots,
exponents, limits, sums, matrices), serialization to LaTeX & SmartSolver queries,
and parsing LaTeX back into editable 2D visual boxes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


class MathNode:
    """Base class for all nodes inside a MathRow."""

    def child_rows(self) -> list[MathRow]:
        """Ordered editable slots (left-to-right / natural tab order)."""
        return []

    def to_latex(self) -> str:
        return ""

    def to_expr(self) -> str:
        """Convert to expression syntax understood by core.parser / SmartSolver."""
        return ""

    def has_empty_required_slot(self) -> bool:
        return any(r.is_effectively_empty() for r in self.child_rows())


@dataclass(eq=False)
class MathRow:
    """An editable horizontal sequence of MathNodes (a single visual slot / box)."""

    items: list[MathNode] = field(default_factory=list)
    parent: MathNode | None = field(default=None, repr=False, compare=False)
    placeholder: str = ""

    def __post_init__(self) -> None:
        self._rebind_children()

    def _rebind_children(self) -> None:
        for node in self.items:
            for child in node.child_rows():
                child.parent = node

    def is_empty(self) -> bool:
        return len(self.items) == 0

    def is_effectively_empty(self) -> bool:
        return len(self.items) == 0

    def insert(self, index: int, node: MathNode) -> None:
        index = max(0, min(index, len(self.items)))
        for child in node.child_rows():
            child.parent = node
        self.items.insert(index, node)

    def pop(self, index: int) -> MathNode:
        return self.items.pop(index)

    def to_latex(self) -> str:
        if not self.items:
            return r"\square"
        parts = [n.to_latex() for n in self.items]
        return "".join(parts)

    def to_expr(self) -> str:
        out: list[str] = []
        for idx, node in enumerate(self.items):
            seg = node.to_expr()
            # Insert implicit multiplication space/star only where needed between adjacent templates
            if idx > 0 and isinstance(node, (SqrtNode, ParenNode, FuncNode, FracNode)):
                prev = self.items[idx - 1]
                if isinstance(prev, CharNode) and (prev.ch.isdigit() or prev.ch.isalpha() or prev.ch in ("π", ")")):
                    out.append("*")
                elif isinstance(prev, (ParenNode, PowNode, FracNode, SqrtNode, FuncNode)):
                    out.append("*")
            out.append(seg)
        return "".join(out)

    def has_empty_required_slot(self) -> bool:
        if not self.items:
            return True
        return any(n.has_empty_required_slot() for n in self.items)

    def all_rows_preorder(self) -> list[MathRow]:
        rows = [self]
        for node in self.items:
            for ch in node.child_rows():
                rows.extend(ch.all_rows_preorder())
        return rows


@dataclass
class CharNode(MathNode):
    ch: str

    def to_latex(self) -> str:
        mapping = {
            "*": r" \cdot ",
            "×": r" \times ",
            "÷": r" \div ",
            "−": "-",
            "π": r"\pi ",
            "∞": r"\infty ",
            "≤": r" \le ",
            "≥": r" \ge ",
            "≠": r" \ne ",
            "°": r"^{\circ}",
            "∠": r" \angle ",
            "θ": r"\theta ",
            "α": r"\alpha ",
            "β": r"\beta ",
            " ": r"\ ",
        }
        return mapping.get(self.ch, self.ch)

    def to_expr(self) -> str:
        mapping = {
            "×": "*",
            "·": "*",
            "÷": "/",
            "−": "-",
            "π": "pi",
            "∞": "oo",
            "≤": "<=",
            "≥": ">=",
            "≠": "!=",
            "θ": "t",
        }
        return mapping.get(self.ch, self.ch)


@dataclass
class FracNode(MathNode):
    num: MathRow = field(default_factory=MathRow)
    den: MathRow = field(default_factory=MathRow)

    def __post_init__(self) -> None:
        self.num.parent = self
        self.den.parent = self

    def child_rows(self) -> list[MathRow]:
        return [self.num, self.den]

    def to_latex(self) -> str:
        return f"\\frac{{{self.num.to_latex()}}}{{{self.den.to_latex()}}}"

    def to_expr(self) -> str:
        return f"(({self.num.to_expr()})/({self.den.to_expr()}))"


@dataclass
class SqrtNode(MathNode):
    body: MathRow = field(default_factory=MathRow)
    index: MathRow | None = None

    def __post_init__(self) -> None:
        self.body.parent = self
        if self.index is not None:
            self.index.parent = self

    def child_rows(self) -> list[MathRow]:
        return [self.index, self.body] if self.index is not None else [self.body]

    def to_latex(self) -> str:
        if self.index is not None:
            return f"\\sqrt[{self.index.to_latex()}]{{{self.body.to_latex()}}}"
        return f"\\sqrt{{{self.body.to_latex()}}}"

    def to_expr(self) -> str:
        if self.index is not None:
            return f"nroot({self.index.to_expr()}, {self.body.to_expr()})"
        return f"sqrt({self.body.to_expr()})"


@dataclass
class PowNode(MathNode):
    exp: MathRow = field(default_factory=MathRow)

    def __post_init__(self) -> None:
        self.exp.parent = self

    def child_rows(self) -> list[MathRow]:
        return [self.exp]

    def to_latex(self) -> str:
        return f"^{{{self.exp.to_latex()}}}"

    def to_expr(self) -> str:
        return f"**({self.exp.to_expr()})"


@dataclass
class ParenNode(MathNode):
    body: MathRow = field(default_factory=MathRow)
    left: str = "("
    right: str = ")"

    def __post_init__(self) -> None:
        self.body.parent = self

    def child_rows(self) -> list[MathRow]:
        return [self.body]

    def to_latex(self) -> str:
        if self.left == "|":
            return f"\\left|{self.body.to_latex()}\\right|"
        return f"\\left{self.left}{self.body.to_latex()}\\right{self.right}"

    def to_expr(self) -> str:
        if self.left == "|":
            return f"abs({self.body.to_expr()})"
        return f"({self.body.to_expr()})"


@dataclass
class FuncNode(MathNode):
    name: str
    arg: MathRow = field(default_factory=MathRow)

    def __post_init__(self) -> None:
        self.arg.parent = self

    def child_rows(self) -> list[MathRow]:
        return [self.arg]

    def to_latex(self) -> str:
        disp_map = {
            "sin": r"\sin",
            "cos": r"\cos",
            "tan": r"\tan",
            "cot": r"\cot",
            "asin": r"\sin^{-1}",
            "acos": r"\cos^{-1}",
            "atan": r"\tan^{-1}",
            "ln": r"\ln",
            "log": r"\log",
            "exp": r"\exp",
            "sinh": r"\sinh",
            "cosh": r"\cosh",
            "tanh": r"\tanh",
        }
        fn = disp_map.get(self.name, f"\\operatorname{{{self.name}}}")
        return f"{fn}\\left({self.arg.to_latex()}\\right)"

    def to_expr(self) -> str:
        return f"{self.name}({self.arg.to_expr()})"


@dataclass
class LogBaseNode(MathNode):
    base: MathRow = field(default_factory=MathRow)
    arg: MathRow = field(default_factory=MathRow)

    def __post_init__(self) -> None:
        self.base.parent = self
        self.arg.parent = self

    def child_rows(self) -> list[MathRow]:
        return [self.base, self.arg]

    def to_latex(self) -> str:
        return f"\\log_{{{self.base.to_latex()}}}\\left({self.arg.to_latex()}\\right)"

    def to_expr(self) -> str:
        return f"logb({self.base.to_expr()}, {self.arg.to_expr()})"


@dataclass
class DerivNode(MathNode):
    var: MathRow = field(default_factory=lambda: MathRow([CharNode("x")]))
    body: MathRow = field(default_factory=MathRow)

    def __post_init__(self) -> None:
        self.var.parent = self
        self.body.parent = self

    def child_rows(self) -> list[MathRow]:
        return [self.var, self.body]

    def to_latex(self) -> str:
        return f"\\frac{{d}}{{d{self.var.to_latex()}}}\\left({self.body.to_latex()}\\right)"

    def to_expr(self) -> str:
        v = self.var.to_expr().strip() or "x"
        return f"d/d{v} {self.body.to_expr()}"


@dataclass
class IntegralNode(MathNode):
    body: MathRow = field(default_factory=MathRow)
    var: MathRow = field(default_factory=lambda: MathRow([CharNode("x")]))
    lower: MathRow | None = None
    upper: MathRow | None = None

    def __post_init__(self) -> None:
        self.body.parent = self
        self.var.parent = self
        if self.lower is not None:
            self.lower.parent = self
        if self.upper is not None:
            self.upper.parent = self

    def child_rows(self) -> list[MathRow]:
        rows: list[MathRow] = []
        if self.lower is not None:
            rows.append(self.lower)
        if self.upper is not None:
            rows.append(self.upper)
        rows.append(self.body)
        rows.append(self.var)
        return rows

    def to_latex(self) -> str:
        bounds = ""
        if self.lower is not None and self.upper is not None:
            bounds = f"_{{{self.lower.to_latex()}}}^{{{self.upper.to_latex()}}}"
        return f"\\int{bounds} {self.body.to_latex()}\\, d{self.var.to_latex()}"

    def to_expr(self) -> str:
        if self.lower is not None and self.upper is not None:
            lo = self.lower.to_expr().strip()
            hi = self.upper.to_expr().strip()
            if lo and hi:
                return f"integrate {self.body.to_expr()} from {lo} to {hi}"
        return f"integrate {self.body.to_expr()}"


@dataclass
class LimitNode(MathNode):
    var: MathRow = field(default_factory=lambda: MathRow([CharNode("x")]))
    point: MathRow = field(default_factory=lambda: MathRow([CharNode("0")]))
    body: MathRow = field(default_factory=MathRow)

    def __post_init__(self) -> None:
        self.var.parent = self
        self.point.parent = self
        self.body.parent = self

    def child_rows(self) -> list[MathRow]:
        return [self.var, self.point, self.body]

    def to_latex(self) -> str:
        return f"\\lim_{{{self.var.to_latex()} \\to {self.point.to_latex()}}} {self.body.to_latex()}"

    def to_expr(self) -> str:
        v = self.var.to_expr().strip() or "x"
        pt = self.point.to_expr().strip() or "0"
        return f"limit {self.body.to_expr()} as {v}->{pt}"


@dataclass
class BigOpNode(MathNode):
    op: str = "sum"  # "sum" or "prod"
    var: MathRow = field(default_factory=lambda: MathRow([CharNode("k")]))
    lower: MathRow = field(default_factory=lambda: MathRow([CharNode("1")]))
    upper: MathRow = field(default_factory=MathRow)
    body: MathRow = field(default_factory=MathRow)

    def __post_init__(self) -> None:
        self.var.parent = self
        self.lower.parent = self
        self.upper.parent = self
        self.body.parent = self

    def child_rows(self) -> list[MathRow]:
        return [self.var, self.lower, self.upper, self.body]

    def to_latex(self) -> str:
        cmd = r"\sum" if self.op == "sum" else r"\prod"
        return f"{cmd}_{{{self.var.to_latex()}={self.lower.to_latex()}}}^{{{self.upper.to_latex()}}} {self.body.to_latex()}"

    def to_expr(self) -> str:
        v = self.var.to_expr().strip() or "k"
        lo = self.lower.to_expr().strip() or "1"
        hi = self.upper.to_expr().strip() or "10"
        return f"{self.op} {self.body.to_expr()} from {v}={lo} to {hi}"


@dataclass
class MatrixNode(MathNode):
    cells: list[list[MathRow]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.cells:
            self.cells = [[MathRow(), MathRow()], [MathRow(), MathRow()]]
        for row in self.cells:
            for cell in row:
                cell.parent = self

    @property
    def n_rows(self) -> int:
        return len(self.cells)

    @property
    def n_cols(self) -> int:
        return len(self.cells[0]) if self.cells else 0

    def child_rows(self) -> list[MathRow]:
        return [cell for row in self.cells for cell in row]

    def to_latex(self) -> str:
        row_strs = [" & ".join(cell.to_latex() for cell in row) for row in self.cells]
        return r"\begin{bmatrix}" + r" \\ ".join(row_strs) + r"\end{bmatrix}"

    def to_expr(self) -> str:
        rows_s = ["[" + ", ".join(c.to_expr().strip() or "0" for c in row) + "]" for row in self.cells]
        return "[" + ", ".join(rows_s) + "]"


class MathDocument:
    """Editable 2D math document with Casio/Photomath cursor & slot navigation."""

    def __init__(self, root: MathRow | None = None) -> None:
        self.root: MathRow = root if root is not None else MathRow()
        self.cursor_row: MathRow = self.root
        self.cursor_idx: int = len(self.root.items)

    def clear(self) -> None:
        self.root = MathRow()
        self.cursor_row = self.root
        self.cursor_idx = 0

    def is_empty(self) -> bool:
        return self.root.is_empty()

    def _find_parent_row_and_index(self, target_node: MathNode) -> tuple[MathRow, int] | None:
        def _dfs(row: MathRow) -> tuple[MathRow, int] | None:
            for idx, node in enumerate(row.items):
                if node is target_node:
                    return row, idx
                for ch in node.child_rows():
                    found = _dfs(ch)
                    if found is not None:
                        return found
            return None

        return _dfs(self.root)

    def insert_char(self, ch: str) -> None:
        # Smart Photomath shortcuts!
        if ch == "/":
            self.insert_fraction_from_left()
            return
        if ch == "^":
            self.insert_power()
            return
        if ch == "(":
            self.insert_parens("(", ")")
            return
        if ch == "|":
            self.insert_parens("|", "|")
            return
        if ch == ")":
            # If inside parens at end, jump cleanly out of parens
            if isinstance(self.cursor_row.parent, (ParenNode, FuncNode)):
                res = self._find_parent_row_and_index(self.cursor_row.parent)
                if res is not None:
                    self.cursor_row, idx = res
                    self.cursor_idx = idx + 1
                    return
            return
        if ch == "*":
            ch = "×"
        elif ch == "-":
            ch = "−"

        self.cursor_row.insert(self.cursor_idx, CharNode(ch))
        self.cursor_idx += 1

    def insert_text_chars(self, text: str) -> None:
        for ch in text:
            self.cursor_row.insert(self.cursor_idx, CharNode(ch))
            self.cursor_idx += 1

    def insert_fraction_from_left(self) -> None:
        """Grab preceding number/symbol/paren into numerator, place cursor in denominator."""
        grabbed: list[MathNode] = []
        while self.cursor_idx > 0:
            prev = self.cursor_row.items[self.cursor_idx - 1]
            if isinstance(prev, CharNode) and prev.ch in ("+", "−", "-", "×", "÷", "=", "<", ">", "≤", "≥", ",", " "):
                break
            grabbed.insert(0, self.cursor_row.pop(self.cursor_idx - 1))
            self.cursor_idx -= 1

        frac = FracNode(num=MathRow(grabbed), den=MathRow())
        self.cursor_row.insert(self.cursor_idx, frac)
        if grabbed:
            self.cursor_row = frac.den
            self.cursor_idx = 0
        else:
            self.cursor_row = frac.num
            self.cursor_idx = 0

    def insert_fraction_empty(self) -> None:
        frac = FracNode()
        self.cursor_row.insert(self.cursor_idx, frac)
        self.cursor_row = frac.num
        self.cursor_idx = 0

    def insert_sqrt(self, with_index: bool = False, default_index: str = "") -> None:
        idx_row = MathRow([CharNode(c) for c in default_index]) if with_index else None
        node = SqrtNode(body=MathRow(), index=idx_row)
        self.cursor_row.insert(self.cursor_idx, node)
        if with_index and not default_index and node.index is not None:
            self.cursor_row = node.index
            self.cursor_idx = 0
        else:
            self.cursor_row = node.body
            self.cursor_idx = 0

    def insert_power(self, preset: str = "") -> None:
        exp_row = MathRow([CharNode(c) for c in preset])
        node = PowNode(exp=exp_row)
        self.cursor_row.insert(self.cursor_idx, node)
        if preset:
            self.cursor_idx += 1
        else:
            self.cursor_row = node.exp
            self.cursor_idx = 0

    def insert_parens(self, left: str = "(", right: str = ")") -> None:
        node = ParenNode(body=MathRow(), left=left, right=right)
        self.cursor_row.insert(self.cursor_idx, node)
        self.cursor_row = node.body
        self.cursor_idx = 0

    def insert_func(self, name: str) -> None:
        node = FuncNode(name=name, arg=MathRow())
        self.cursor_row.insert(self.cursor_idx, node)
        self.cursor_row = node.arg
        self.cursor_idx = 0

    def insert_log_base(self) -> None:
        node = LogBaseNode()
        self.cursor_row.insert(self.cursor_idx, node)
        self.cursor_row = node.base
        self.cursor_idx = 0

    def insert_derivative(self) -> None:
        node = DerivNode(var=MathRow([CharNode("x")]), body=MathRow())
        self.cursor_row.insert(self.cursor_idx, node)
        self.cursor_row = node.body
        self.cursor_idx = 0

    def insert_integral(self, definite: bool = True) -> None:
        node = IntegralNode(
            body=MathRow(),
            var=MathRow([CharNode("x")]),
            lower=MathRow() if definite else None,
            upper=MathRow() if definite else None,
        )
        self.cursor_row.insert(self.cursor_idx, node)
        self.cursor_row = node.lower if definite and node.lower is not None else node.body
        self.cursor_idx = 0

    def insert_limit(self) -> None:
        node = LimitNode(var=MathRow([CharNode("x")]), point=MathRow(), body=MathRow())
        self.cursor_row.insert(self.cursor_idx, node)
        self.cursor_row = node.point
        self.cursor_idx = 0

    def insert_big_op(self, op: str = "sum") -> None:
        node = BigOpNode(op=op, var=MathRow([CharNode("k")]), lower=MathRow([CharNode("1")]), upper=MathRow(), body=MathRow())
        self.cursor_row.insert(self.cursor_idx, node)
        self.cursor_row = node.upper
        self.cursor_idx = 0

    def insert_matrix(self, rows: int = 2, cols: int = 2) -> None:
        cells = [[MathRow() for _ in range(cols)] for _ in range(rows)]
        node = MatrixNode(cells=cells)
        self.cursor_row.insert(self.cursor_idx, node)
        self.cursor_row = node.cells[0][0]
        self.cursor_idx = 0

    def backspace(self) -> None:
        if self.cursor_idx > 0:
            prev = self.cursor_row.items[self.cursor_idx - 1]
            children = prev.child_rows()
            if children:
                # If template is completely empty, delete it cleanly; otherwise enter its last slot
                if all(c.is_empty() for c in children):
                    self.cursor_row.pop(self.cursor_idx - 1)
                    self.cursor_idx -= 1
                else:
                    self.cursor_row = children[-1]
                    self.cursor_idx = len(self.cursor_row.items)
            else:
                self.cursor_row.pop(self.cursor_idx - 1)
                self.cursor_idx -= 1
            return

        # Cursor is at index 0 of a nested slot -> unwrap or delete empty parent node
        parent_node = self.cursor_row.parent
        if parent_node is None:
            return
        loc = self._find_parent_row_and_index(parent_node)
        if loc is None:
            return
        prow, pidx = loc
        children = parent_node.child_rows()
        if all(c.is_empty() for c in children):
            prow.pop(pidx)
            self.cursor_row = prow
            self.cursor_idx = pidx
        elif isinstance(parent_node, (ParenNode, SqrtNode, PowNode, FuncNode)) and len(children) == 1:
            # Unwrap single-slot container cleanly
            inner = list(children[0].items)
            prow.pop(pidx)
            for offset, item in enumerate(inner):
                prow.insert(pidx + offset, item)
            self.cursor_row = prow
            self.cursor_idx = pidx
        else:
            # Move cursor just before the node
            self.cursor_row = prow
            self.cursor_idx = pidx

    def delete_forward(self) -> None:
        if self.cursor_idx < len(self.cursor_row.items):
            self.cursor_row.pop(self.cursor_idx)

    def move_left(self) -> None:
        if self.cursor_idx > 0:
            prev = self.cursor_row.items[self.cursor_idx - 1]
            children = prev.child_rows()
            if children:
                self.cursor_row = children[-1]
                self.cursor_idx = len(self.cursor_row.items)
            else:
                self.cursor_idx -= 1
            return

        parent_node = self.cursor_row.parent
        if parent_node is None:
            return
        children = parent_node.child_rows()
        c_pos = children.index(self.cursor_row)
        if c_pos > 0:
            self.cursor_row = children[c_pos - 1]
            self.cursor_idx = len(self.cursor_row.items)
        else:
            loc = self._find_parent_row_and_index(parent_node)
            if loc is not None:
                self.cursor_row, self.cursor_idx = loc

    def move_right(self) -> None:
        if self.cursor_idx < len(self.cursor_row.items):
            nxt = self.cursor_row.items[self.cursor_idx]
            children = nxt.child_rows()
            if children:
                self.cursor_row = children[0]
                self.cursor_idx = 0
            else:
                self.cursor_idx += 1
            return

        parent_node = self.cursor_row.parent
        if parent_node is None:
            return
        children = parent_node.child_rows()
        c_pos = children.index(self.cursor_row)
        if c_pos + 1 < len(children):
            self.cursor_row = children[c_pos + 1]
            self.cursor_idx = 0
        else:
            loc = self._find_parent_row_and_index(parent_node)
            if loc is not None:
                self.cursor_row, idx = loc
                self.cursor_idx = idx + 1

    def move_up(self) -> None:
        p = self.cursor_row.parent
        if isinstance(p, FracNode) and self.cursor_row is p.den:
            self.cursor_row = p.num
            self.cursor_idx = min(self.cursor_idx, len(p.num.items))
        elif isinstance(p, IntegralNode) and self.cursor_row is p.lower and p.upper is not None:
            self.cursor_row = p.upper
            self.cursor_idx = len(p.upper.items)
        elif isinstance(p, BigOpNode) and self.cursor_row in (p.var, p.lower):
            self.cursor_row = p.upper
            self.cursor_idx = len(p.upper.items)
        elif isinstance(p, MatrixNode):
            for r, row in enumerate(p.cells):
                for c, cell in enumerate(row):
                    if cell is self.cursor_row and r > 0:
                        self.cursor_row = p.cells[r - 1][c]
                        self.cursor_idx = len(self.cursor_row.items)
                        return
        elif self.cursor_idx < len(self.cursor_row.items) and isinstance(self.cursor_row.items[self.cursor_idx], PowNode):
            pw = self.cursor_row.items[self.cursor_idx]
            assert isinstance(pw, PowNode)
            self.cursor_row = pw.exp
            self.cursor_idx = len(pw.exp.items)

    def move_down(self) -> None:
        p = self.cursor_row.parent
        if isinstance(p, FracNode) and self.cursor_row is p.num:
            self.cursor_row = p.den
            self.cursor_idx = min(self.cursor_idx, len(p.den.items))
        elif isinstance(p, IntegralNode) and self.cursor_row is p.upper and p.lower is not None:
            self.cursor_row = p.lower
            self.cursor_idx = len(p.lower.items)
        elif isinstance(p, BigOpNode) and self.cursor_row is p.upper:
            self.cursor_row = p.lower
            self.cursor_idx = len(p.lower.items)
        elif isinstance(p, MatrixNode):
            for r, row in enumerate(p.cells):
                for c, cell in enumerate(row):
                    if cell is self.cursor_row and r + 1 < p.n_rows:
                        self.cursor_row = p.cells[r + 1][c]
                        self.cursor_idx = len(self.cursor_row.items)
                        return
        elif isinstance(p, PowNode):
            loc = self._find_parent_row_and_index(p)
            if loc is not None:
                self.cursor_row, idx = loc
                self.cursor_idx = idx + 1

    def move_next_slot(self) -> None:
        """Tab key: jump to the next editable slot in document order."""
        rows = self.root.all_rows_preorder()
        if self.cursor_row in rows:
            idx = rows.index(self.cursor_row)
            nxt = rows[(idx + 1) % len(rows)]
            self.cursor_row = nxt
            self.cursor_idx = len(nxt.items)

    def move_home(self) -> None:
        self.cursor_idx = 0

    def move_end(self) -> None:
        self.cursor_idx = len(self.cursor_row.items)

    def to_latex(self) -> str:
        return self.root.to_latex() if not self.root.is_empty() else ""

    def to_query(self) -> str:
        """Convert visual AST into SmartSolver query string."""
        if self.root.is_empty():
            return ""
        # Check if root is a single matrix -> default to det/matrix analysis
        if len(self.root.items) == 1 and isinstance(self.root.items[0], MatrixNode):
            return f"det {self.root.items[0].to_expr()}"
        return self.root.to_expr()

    def has_incomplete_boxes(self) -> bool:
        return self.root.has_empty_required_slot()


# ---------------------------------------------------------------------------
# Lightweight LaTeX / Textbook String -> MathRow Parser (for pasting LaTeX & examples!)
# ---------------------------------------------------------------------------

def _read_braced(s: str, pos: int) -> tuple[str, int]:
    """Read {...} or single token starting at pos."""
    n = len(s)
    while pos < n and s[pos].isspace():
        pos += 1
    if pos >= n:
        return "", pos
    if s[pos] == "{":
        depth = 0
        start = pos + 1
        while pos < n:
            if s[pos] == "{":
                depth += 1
            elif s[pos] == "}":
                depth -= 1
                if depth == 0:
                    return s[start:pos], pos + 1
            pos += 1
        return s[start:], n
    return s[pos], pos + 1


def _read_bracketed(s: str, pos: int) -> tuple[str | None, int]:
    n = len(s)
    while pos < n and s[pos].isspace():
        pos += 1
    if pos < n and s[pos] == "[":
        depth = 0
        start = pos + 1
        while pos < n:
            if s[pos] == "[":
                depth += 1
            elif s[pos] == "]":
                depth -= 1
                if depth == 0:
                    return s[start:pos], pos + 1
            pos += 1
    return None, pos


def _read_paren_group(s: str, pos: int) -> tuple[str | None, int]:
    n = len(s)
    while pos < n and s[pos].isspace():
        pos += 1
    if s[pos : pos + 6] == r"\left(":
        pos += 6
        depth = 1
        start = pos
        while pos < n:
            if s[pos : pos + 6] == r"\left(":
                depth += 1
                pos += 6
            elif s[pos : pos + 7] == r"\right)":
                depth -= 1
                if depth == 0:
                    return s[start:pos], pos + 7
                pos += 7
            else:
                pos += 1
        return s[start:], n
    if pos < n and s[pos] == "(":
        depth = 0
        start = pos + 1
        while pos < n:
            if s[pos] == "(":
                depth += 1
            elif s[pos] == ")":
                depth -= 1
                if depth == 0:
                    return s[start:pos], pos + 1
            pos += 1
        return s[start:], n
    return None, pos


def parse_latex_to_row(text: str) -> MathRow:
    """Parse LaTeX or natural math string into an editable 2D MathRow AST."""
    s = text.strip()
    if s.startswith("$$") and s.endswith("$$"):
        s = s[2:-2].strip()
    elif s.startswith("$") and s.endswith("$"):
        s = s[1:-1].strip()

    row = MathRow()
    i = 0
    n = len(s)
    funcs = {"sin", "cos", "tan", "cot", "asin", "acos", "atan", "ln", "log", "exp", "sinh", "cosh", "tanh"}

    while i < n:
        ch = s[i]
        if ch.isspace():
            i += 1
            continue

        # LaTeX commands starting with \
        if ch == "\\":
            if s[i : i + 6] == r"\left(":
                inner, i = _read_paren_group(s, i)
                row.insert(len(row.items), ParenNode(parse_latex_to_row(inner or ""), "(", ")"))
                continue
            if s[i : i + 6] == r"\left|":
                end = s.find(r"\right|", i + 6)
                if end != -1:
                    row.insert(len(row.items), ParenNode(parse_latex_to_row(s[i + 6 : end]), "|", "|"))
                    i = end + 7
                    continue
            if s[i : i + 15] == r"\begin{bmatrix}":
                end = s.find(r"\end{bmatrix}", i + 15)
                if end != -1:
                    body = s[i + 15 : end]
                    mat_rows = [r.strip() for r in body.split(r"\\") if r.strip()]
                    cells = [[parse_latex_to_row(c.strip()) for c in r.split("&")] for r in mat_rows]
                    if cells:
                        row.insert(len(row.items), MatrixNode(cells))
                    i = end + 13
                    continue

            m_cmd = re.match(r"\\([a-zA-Z]+)", s[i:])
            if m_cmd:
                cmd = m_cmd.group(1)
                i += len(m_cmd.group(0))
                if cmd == "frac":
                    num_s, i = _read_braced(s, i)
                    den_s, i = _read_braced(s, i)
                    # Detect derivative \frac{d}{dx}(body)
                    if num_s.strip() == "d" and den_s.strip().startswith("d") and len(den_s.strip()) == 2:
                        var_c = den_s.strip()[1]
                        arg_s, new_i = _read_paren_group(s, i)
                        if arg_s is not None:
                            i = new_i
                            row.insert(len(row.items), DerivNode(parse_latex_to_row(var_c), parse_latex_to_row(arg_s)))
                            continue
                    row.insert(len(row.items), FracNode(parse_latex_to_row(num_s), parse_latex_to_row(den_s)))
                elif cmd == "sqrt":
                    idx_s, i = _read_bracketed(s, i)
                    body_s, i = _read_braced(s, i)
                    row.insert(
                        len(row.items),
                        SqrtNode(parse_latex_to_row(body_s), parse_latex_to_row(idx_s) if idx_s is not None else None),
                    )
                elif cmd == "int":
                    lo_s = hi_s = None
                    while i < n and s[i] in ("_", "^", " "):
                        if s[i] == "_":
                            lo_s, i = _read_braced(s, i + 1)
                        elif s[i] == "^":
                            hi_s, i = _read_braced(s, i + 1)
                        else:
                            i += 1
                    rest = s[i:].strip()
                    m_dx = re.search(r"(?:\\,\s*)?d([a-zA-Z])\s*$", rest)
                    var_s = m_dx.group(1) if m_dx else "x"
                    body_s = rest[: m_dx.start()].strip() if m_dx else rest
                    row.insert(
                        len(row.items),
                        IntegralNode(
                            body=parse_latex_to_row(body_s),
                            var=parse_latex_to_row(var_s),
                            lower=parse_latex_to_row(lo_s) if lo_s is not None else None,
                            upper=parse_latex_to_row(hi_s) if hi_s is not None else None,
                        ),
                    )
                    i = n
                elif cmd == "lim":
                    sub_s = ""
                    if i < n and s[i] == "_":
                        sub_s, i = _read_braced(s, i + 1)
                    m_to = re.split(r"\\to|->", sub_s, maxsplit=1)
                    var_s = m_to[0].strip() if m_to else "x"
                    pt_s = m_to[1].strip() if len(m_to) > 1 else "0"
                    body_s = s[i:].strip()
                    row.insert(
                        len(row.items),
                        LimitNode(parse_latex_to_row(var_s), parse_latex_to_row(pt_s), parse_latex_to_row(body_s)),
                    )
                    i = n
                elif cmd in ("sum", "prod"):
                    sub_s = sup_s = ""
                    while i < n and s[i] in ("_", "^", " "):
                        if s[i] == "_":
                            sub_s, i = _read_braced(s, i + 1)
                        elif s[i] == "^":
                            sup_s, i = _read_braced(s, i + 1)
                        else:
                            i += 1
                    if "=" in sub_s:
                        var_s, lo_s = sub_s.split("=", 1)
                    else:
                        var_s, lo_s = "k", sub_s or "1"
                    body_s = s[i:].strip()
                    row.insert(
                        len(row.items),
                        BigOpNode(
                            op=cmd,
                            var=parse_latex_to_row(var_s.strip()),
                            lower=parse_latex_to_row(lo_s.strip()),
                            upper=parse_latex_to_row(sup_s.strip()),
                            body=parse_latex_to_row(body_s),
                        ),
                    )
                    i = n
                elif cmd == "log" and i < n and s[i] == "_":
                    base_s, i = _read_braced(s, i + 1)
                    arg_s, new_i = _read_paren_group(s, i)
                    if arg_s is not None:
                        i = new_i
                    else:
                        arg_s, i = _read_braced(s, i)
                    row.insert(len(row.items), LogBaseNode(parse_latex_to_row(base_s), parse_latex_to_row(arg_s)))
                elif cmd in funcs:
                    arg_s, new_i = _read_paren_group(s, i)
                    if arg_s is not None:
                        i = new_i
                    else:
                        arg_s, i = _read_braced(s, i)
                    row.insert(len(row.items), FuncNode(cmd, parse_latex_to_row(arg_s)))
                elif cmd == "pi":
                    row.insert(len(row.items), CharNode("π"))
                elif cmd == "infty":
                    row.insert(len(row.items), CharNode("∞"))
                elif cmd in ("times", "cdot"):
                    row.insert(len(row.items), CharNode("×"))
                elif cmd == "div":
                    row.insert(len(row.items), CharNode("÷"))
                elif cmd in ("le", "leq"):
                    row.insert(len(row.items), CharNode("≤"))
                elif cmd in ("ge", "geq"):
                    row.insert(len(row.items), CharNode("≥"))
                elif cmd == "theta":
                    row.insert(len(row.items), CharNode("θ"))
                continue
            i += 1
            continue

        # Superscript ^
        if ch == "^":
            exp_s, i = _read_braced(s, i + 1)
            row.insert(len(row.items), PowNode(parse_latex_to_row(exp_s)))
            continue

        # Parentheses
        if ch == "(":
            inner, i = _read_paren_group(s, i)
            row.insert(len(row.items), ParenNode(parse_latex_to_row(inner or ""), "(", ")"))
            continue

        # Plain named function like sin(...) or sqrt(...)
        m_fn = re.match(r"([a-zA-Z]+)\s*\(", s[i:])
        if m_fn and m_fn.group(1) in (funcs | {"sqrt", "abs"}):
            fn_name = m_fn.group(1)
            paren_pos = i + len(m_fn.group(0)) - 1
            inner, i = _read_paren_group(s, paren_pos)
            if fn_name == "sqrt":
                row.insert(len(row.items), SqrtNode(parse_latex_to_row(inner or "")))
            elif fn_name == "abs":
                row.insert(len(row.items), ParenNode(parse_latex_to_row(inner or ""), "|", "|"))
            else:
                row.insert(len(row.items), FuncNode(fn_name, parse_latex_to_row(inner or "")))
            continue

        # Plain operators / symbols
        if ch == "*":
            row.insert(len(row.items), CharNode("×"))
        elif ch == "-":
            row.insert(len(row.items), CharNode("−"))
        else:
            row.insert(len(row.items), CharNode(ch))
        i += 1

    return row

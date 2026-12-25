"""Spreadsheet formula evaluation engine (Casio fx-991EX Mode 8: Spreadsheet)."""

from __future__ import annotations

import math
import re
from typing import Any


def col_index_to_letter(idx: int) -> str:
    res = ""
    n = idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def letter_to_col_index(col: str) -> int:
    idx = 0
    for ch in col.upper():
        idx = idx * 26 + (ord(ch) - 64)
    return idx - 1


def parse_cell_ref(ref: str) -> tuple[int, int]:
    m = re.match(r"^\$?([A-Za-z]+)\$?(\d+)$", ref.strip())
    if not m:
        raise ValueError(f"Invalid cell reference: {ref}")
    col = letter_to_col_index(m.group(1))
    row = int(m.group(2)) - 1
    return row, col


class SpreadsheetEngine:
    """Evaluates Excel/Casio-style spreadsheet formulas with dependency tracking."""

    def __init__(self, rows: int = 20, cols: int = 8) -> None:
        self.rows = rows
        self.cols = cols
        self.raw: dict[tuple[int, int], str] = {}
        self.values: dict[tuple[int, int], float | str] = {}

    def set_cell(self, row: int, col: int, text: str) -> None:
        cleaned = text.strip()
        if not cleaned:
            self.raw.pop((row, col), None)
        else:
            self.raw[(row, col)] = cleaned

    def get_raw(self, row: int, col: int) -> str:
        return self.raw.get((row, col), "")

    def get_display(self, row: int, col: int) -> str:
        val = self.values.get((row, col), "")
        if isinstance(val, float):
            if abs(val - round(val)) < 1e-10 and abs(val) < 1e12:
                return str(int(round(val)))
            return f"{val:.8g}"
        return str(val)

    def recalculate(self) -> dict[tuple[int, int], float | str]:
        self.values = {}
        for coord in list(self.raw.keys()):
            self._eval_cell(coord, set())
        return self.values

    def _eval_cell(self, coord: tuple[int, int], visiting: set[tuple[int, int]]) -> float | str:
        if coord in self.values:
            return self.values[coord]
        text = self.raw.get(coord, "")
        if not text:
            return 0.0
        if coord in visiting:
            self.values[coord] = "#CYCLE!"
            return "#CYCLE!"
        if not text.startswith("="):
            try:
                num = float(text)
                self.values[coord] = num
                return num
            except ValueError:
                self.values[coord] = text
                return text

        visiting.add(coord)
        try:
            res = self._eval_formula(text[1:], visiting)
            self.values[coord] = res
            return res
        except Exception as exc:
            err = f"#ERR: {exc}"
            self.values[coord] = err
            return err
        finally:
            visiting.discard(coord)

    def _expand_range(self, start_ref: str, end_ref: str, visiting: set[tuple[int, int]]) -> list[float]:
        r1, c1 = parse_cell_ref(start_ref)
        r2, c2 = parse_cell_ref(end_ref)
        nums: list[float] = []
        for r in range(min(r1, r2), max(r1, r2) + 1):
            for c in range(min(c1, c2), max(c1, c2) + 1):
                val = self._eval_cell((r, c), visiting)
                if isinstance(val, (int, float)):
                    nums.append(float(val))
        return nums

    def _eval_formula(self, expr: str, visiting: set[tuple[int, int]]) -> float:
        work = expr.strip().replace("^", "**")

        # Replace range aggregate functions: SUM(A1:A5), AVG/MEAN, MIN, MAX, COUNT, STDEV
        def _agg_repl(m: re.Match[str]) -> str:
            fn = m.group(1).upper()
            nums = self._expand_range(m.group(2), m.group(3), visiting)
            if not nums:
                return "0.0"
            if fn == "SUM":
                return str(sum(nums))
            if fn in ("AVG", "AVERAGE", "MEAN"):
                return str(sum(nums) / len(nums))
            if fn == "MIN":
                return str(min(nums))
            if fn == "MAX":
                return str(max(nums))
            if fn == "COUNT":
                return str(len(nums))
            if fn in ("STDEV", "STD"):
                mean = sum(nums) / len(nums)
                var = sum((x - mean) ** 2 for x in nums) / max(1, len(nums) - 1)
                return str(math.sqrt(var))
            raise ValueError(f"Unknown function {fn}")

        work = re.sub(
            r"\b(SUM|AVG|AVERAGE|MEAN|MIN|MAX|COUNT|STDEV|STD)\s*\(\s*(\$?[A-Za-z]+\$?\d+)\s*:\s*(\$?[A-Za-z]+\$?\d+)\s*\)",
            _agg_repl,
            work,
            flags=re.IGNORECASE,
        )

        # Replace single cell references like A1, B12
        def _cell_repl(m: re.Match[str]) -> str:
            ref = m.group(0)
            rc = parse_cell_ref(ref)
            val = self._eval_cell(rc, visiting)
            if isinstance(val, (int, float)):
                return f"({float(val)})"
            raise ValueError(f"Non-numeric cell {ref}")

        work = re.sub(r"(?<![A-Za-z0-9_])\$?[A-Za-z]{1,2}\$?\d+\b", _cell_repl, work)

        safe_env: dict[str, Any] = {
            "__builtins__": {},
            "sin": math.sin,
            "cos": math.cos,
            "tan": math.tan,
            "sqrt": math.sqrt,
            "abs": abs,
            "ln": math.log,
            "log": math.log10,
            "exp": math.exp,
            "pi": math.pi,
            "e": math.e,
            "pow": pow,
            "round": round,
            "min": min,
            "max": max,
        }
        val = eval(work, safe_env, {})  # noqa: S307
        return float(val)

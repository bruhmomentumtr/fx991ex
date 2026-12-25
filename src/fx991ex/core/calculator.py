"""Stateful Casio fx-991EX scientific calculator engine."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

import sympy as sp

from .parser import AngleMode, parse_math, safe_to_latex, try_float

NumberFormat = Literal["NORM", "FIX", "SCI", "ENG"]


@dataclass
class CalcResult:
    raw_input: str
    expr: sp.Expr | None = None
    exact_str: str = ""
    exact_latex: str = ""
    decimal_str: str = ""
    formatted_str: str = ""
    fraction_str: str = ""
    mixed_fraction_str: str = ""
    dms_str: str = ""
    prime_factors_str: str = ""
    eng_str: str = ""
    polar_str: str = ""
    is_complex: bool = False
    is_symbolic: bool = False
    error: str | None = None


def format_dms(deg_value: float) -> str:
    """Convert decimal degrees to Casio ° ′ ″ string."""
    sign = "-" if deg_value < 0 else ""
    v = abs(deg_value)
    d = int(v)
    rem = (v - d) * 60.0
    m = int(rem)
    s = (rem - m) * 60.0
    if abs(s - 60.0) < 1e-6:
        s = 0.0
        m += 1
    if m >= 60:
        m = 0
        d += 1
    return f"{sign}{d}° {m}′ {s:.2f}″"


def format_engineering(value: float, digits: int = 6, shift: int = 0) -> str:
    """Format a number in engineering notation (power of 10 multiple of 3)."""
    if value == 0 or not math.isfinite(value):
        return f"{value}"
    exp = int(math.floor(math.log10(abs(value)) / 3.0) * 3) + (shift * 3)
    mantissa = value / (10.0**exp)
    prefixes = {
        -15: "f",
        -12: "p",
        -9: "n",
        -6: "µ",
        -3: "m",
        0: "",
        3: "k",
        6: "M",
        9: "G",
        12: "T",
        15: "P",
    }
    prefix = prefixes.get(exp, "")
    prefix_note = f" ({prefix})" if prefix else ""
    return f"{mantissa:.{digits}g} × 10^{exp}{prefix_note}"


def format_prime_factors(n: int) -> str:
    """Casio FACT key: prime factorization of an integer."""
    if n == 0:
        return "0"
    sign = "-" if n < 0 else ""
    factors = sp.factorint(abs(n))
    if not factors:
        return str(n)
    sup = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
    parts = []
    for p, exp in sorted(factors.items()):
        if exp == 1:
            parts.append(str(p))
        else:
            parts.append(f"{p}{str(exp).translate(sup)}")
    return sign + " × ".join(parts)


def format_number(value: float, fmt: NumberFormat, digits: int = 10) -> str:
    """Format real float according to NORM / FIX / SCI / ENG settings."""
    if not math.isfinite(value):
        return str(value)
    if abs(value) < 1e-14:
        value = 0.0
    if fmt == "FIX":
        return f"{value:.{digits}f}"
    if fmt == "SCI":
        return f"{value:.{digits}e}"
    if fmt == "ENG":
        return format_engineering(value, digits=max(4, min(digits, 8)))
    # NORM
    if value != 0 and (abs(value) >= 1e10 or abs(value) < 1e-4):
        return f"{value:.{digits}g}"
    text = f"{value:.{digits}f}".rstrip("0").rstrip(".")
    return text if text != "-0" else "0"


class ScientificCalculator:
    """Stateful Casio fx-991EX calculator with memory, angle modes, and S<=>D."""

    def __init__(self) -> None:
        self.angle_mode: AngleMode = "DEG"
        self.number_format: NumberFormat = "NORM"
        self.precision: int = 10
        self.variables: dict[str, sp.Expr] = {
            "Ans": sp.Integer(0),
            "PreAns": sp.Integer(0),
            "A": sp.Integer(0),
            "B": sp.Integer(0),
            "C": sp.Integer(0),
            "D": sp.Integer(0),
            "E": sp.Integer(0),
            "F": sp.Integer(0),
            "M": sp.Integer(0),
        }
        self.show_decimal_primary: bool = False

    def set_variable(self, name: str, value: sp.Expr | float | int | str) -> sp.Expr:
        if isinstance(value, str):
            val = parse_math(value, angle_mode=self.angle_mode, variables=self.variables)
        else:
            val = sp.sympify(value)
        self.variables[name] = val
        return val

    def memory_add(self, expr: sp.Expr | None = None) -> sp.Expr:
        delta = expr if expr is not None else self.variables["Ans"]
        self.variables["M"] = sp.simplify(self.variables["M"] + delta)
        return self.variables["M"]

    def memory_sub(self, expr: sp.Expr | None = None) -> sp.Expr:
        delta = expr if expr is not None else self.variables["Ans"]
        self.variables["M"] = sp.simplify(self.variables["M"] - delta)
        return self.variables["M"]

    def clear_variables(self) -> None:
        for k in list(self.variables.keys()):
            self.variables[k] = sp.Integer(0)

    def evaluate(self, expression: str, update_ans: bool = True) -> CalcResult:
        raw = expression.strip()
        if not raw:
            return CalcResult(raw_input="", error="Empty expression")

        # Handle STO assignment like "5 -> A" or "A := 5"
        assign_var: str | None = None
        if "->" in raw and not raw.lower().startswith("lim"):
            lhs, rhs = raw.rsplit("->", 1)
            candidate = rhs.strip()
            if candidate in {"A", "B", "C", "D", "E", "F", "M", "x", "y"}:
                assign_var = candidate
                raw_eval = lhs.strip()
            else:
                raw_eval = raw
        elif ":=" in raw:
            lhs, rhs = raw.split(":=", 1)
            assign_var = lhs.strip()
            raw_eval = rhs.strip()
        else:
            raw_eval = raw

        try:
            # Don't shadow free symbolic variables x, y unless explicitly set by user
            active_vars = {
                k: v for k, v in self.variables.items() if k not in {"x", "y"} or k in self.variables
            }
            parsed = parse_math(raw_eval, angle_mode=self.angle_mode, variables=active_vars)
            simplified = sp.simplify(parsed)
        except Exception as exc:
            return CalcResult(raw_input=raw, error=str(exc))

        result = CalcResult(raw_input=raw, expr=simplified)

        # Handle Tuple results (e.g., Pol(x,y) or Rec(r,θ))
        if isinstance(simplified, sp.Tuple):
            result.exact_str = str(simplified)
            result.exact_latex = safe_to_latex(simplified)
            nums = [format_number(try_float(v) or 0.0, self.number_format, 6) for v in simplified]
            result.decimal_str = "(" + ", ".join(nums) + ")"
            result.formatted_str = result.decimal_str
            return result

        free_syms = simplified.free_symbols
        result.is_symbolic = len(free_syms) > 0
        result.exact_str = str(simplified)
        result.exact_latex = safe_to_latex(simplified)

        if not result.is_symbolic:
            if update_ans:
                self.variables["PreAns"] = self.variables["Ans"]
                self.variables["Ans"] = simplified
            if assign_var:
                self.variables[assign_var] = simplified

            try:
                cval = complex(sp.N(simplified, 15))
                if abs(cval.imag) > 1e-12:
                    result.is_complex = True
                    re_s = format_number(cval.real, self.number_format, 6)
                    im_abs = format_number(abs(cval.imag), self.number_format, 6)
                    sign = "+" if cval.imag >= 0 else "-"
                    result.decimal_str = f"{re_s} {sign} {im_abs}i"
                    result.formatted_str = result.decimal_str
                    r = math.hypot(cval.real, cval.imag)
                    ang_rad = math.atan2(cval.imag, cval.real)
                    if self.angle_mode == "DEG":
                        ang = math.degrees(ang_rad)
                        unit = "°"
                    elif self.angle_mode == "GRAD":
                        ang = ang_rad * 200.0 / math.pi
                        unit = "ᵍ"
                    else:
                        ang = ang_rad
                        unit = " rad"
                    result.polar_str = f"{format_number(r, 'NORM', 6)} ∠ {format_number(ang, 'NORM', 4)}{unit}"
                else:
                    rval = cval.real
                    result.decimal_str = format_number(rval, "NORM", self.precision)
                    result.formatted_str = format_number(rval, self.number_format, self.precision)
                    result.dms_str = format_dms(rval)
                    result.eng_str = format_engineering(rval)

                    if simplified.is_Integer:
                        iv = int(simplified)
                        if abs(iv) <= 10**12:
                            result.prime_factors_str = format_prime_factors(iv)
                    elif simplified.is_Rational:
                        p, q = simplified.as_numer_denom()
                        result.fraction_str = f"{p}/{q}"
                        if abs(int(p)) > int(q) and int(q) > 1:
                            whole = int(abs(int(p)) // int(q))
                            rem = int(abs(int(p)) % int(q))
                            sign = "-" if int(p) < 0 else ""
                            result.mixed_fraction_str = f"{sign}{whole} {rem}/{q}"
                    else:
                        # Offer rational approximation if close
                        rat = sp.nsimplify(rval, tolerance=1e-9, rational=True)
                        if rat.is_Rational and rat.q <= 10000 and abs(float(rat) - rval) < 1e-10:
                            result.fraction_str = f"{rat.p}/{rat.q}"
            except Exception:
                result.decimal_str = result.exact_str
                result.formatted_str = result.exact_str
        else:
            result.formatted_str = result.exact_str

        return result

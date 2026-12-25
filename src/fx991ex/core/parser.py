"""Flexible math expression parser supporting Casio fx-991EX & WolframAlpha syntax."""

from __future__ import annotations

import math
import random
import re
from typing import Any, Literal

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    factorial_notation,
    implicit_application,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

AngleMode = Literal["DEG", "RAD", "GRAD"]

TRANSFORMATIONS = (
    standard_transformations
    + (
        implicit_multiplication_application,
        implicit_application,
        convert_xor,
        factorial_notation,
    )
)

# Superscript digits mapping for Unicode powers like x², 10⁻³, etc.
_SUPERSCRIPT_MAP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻", "0123456789+-")


def _angle_scale(angle_mode: AngleMode) -> sp.Expr:
    if angle_mode == "DEG":
        return sp.pi / sp.Integer(180)
    if angle_mode == "GRAD":
        return sp.pi / sp.Integer(200)
    return sp.Integer(1)


def _make_trig_dict(angle_mode: AngleMode) -> dict[str, Any]:
    scale = _angle_scale(angle_mode)
    if angle_mode == "RAD":
        return {
            "sin": sp.sin,
            "cos": sp.cos,
            "tan": sp.tan,
            "cot": sp.cot,
            "sec": sp.sec,
            "csc": sp.csc,
            "asin": sp.asin,
            "acos": sp.acos,
            "atan": sp.atan,
            "acot": sp.acot,
            "arcsin": sp.asin,
            "arccos": sp.acos,
            "arctan": sp.atan,
            "atan2": sp.atan2,
        }
    return {
        "sin": lambda v: sp.sin(sp.sympify(v) * scale),
        "cos": lambda v: sp.cos(sp.sympify(v) * scale),
        "tan": lambda v: sp.tan(sp.sympify(v) * scale),
        "cot": lambda v: sp.cot(sp.sympify(v) * scale),
        "sec": lambda v: sp.sec(sp.sympify(v) * scale),
        "csc": lambda v: sp.csc(sp.sympify(v) * scale),
        "asin": lambda v: sp.asin(sp.sympify(v)) / scale,
        "acos": lambda v: sp.acos(sp.sympify(v)) / scale,
        "atan": lambda v: sp.atan(sp.sympify(v)) / scale,
        "acot": lambda v: sp.acot(sp.sympify(v)) / scale,
        "arcsin": lambda v: sp.asin(sp.sympify(v)) / scale,
        "arccos": lambda v: sp.acos(sp.sympify(v)) / scale,
        "arctan": lambda v: sp.atan(sp.sympify(v)) / scale,
        "atan2": lambda y, x: sp.atan2(sp.sympify(y), sp.sympify(x)) / scale,
    }


def _casio_log(*args: Any) -> sp.Expr:
    """Casio log(x) is base-10; log(x, base) supports custom base."""
    if len(args) == 1:
        return sp.log(args[0], 10)
    if len(args) == 2:
        return sp.log(args[0], args[1])
    raise ValueError("log() expects 1 or 2 arguments")


def _casio_log_base(base: Any, val: Any) -> sp.Expr:
    """Casio log_b(x) helper: logb(base, value)."""
    return sp.log(val, base)


def _casio_ncr(n: Any, r: Any) -> sp.Expr:
    return sp.binomial(n, r)


def _casio_npr(n: Any, r: Any) -> sp.Expr:
    n_s, r_s = sp.sympify(n), sp.sympify(r)
    return sp.factorial(n_s) / sp.factorial(n_s - r_s)


def _casio_cbrt(x: Any) -> sp.Expr:
    return sp.real_root(x, 3)


def _casio_nroot(n: Any, x: Any) -> sp.Expr:
    return sp.root(x, n)


def _casio_pol(x: Any, y: Any, angle_mode: AngleMode = "DEG") -> sp.Tuple:
    xs, ys = sp.sympify(x), sp.sympify(y)
    r = sp.sqrt(xs**2 + ys**2)
    theta = sp.atan2(ys, xs) / _angle_scale(angle_mode)
    return sp.Tuple(sp.simplify(r), sp.simplify(theta))


def _casio_rec(r: Any, theta: Any, angle_mode: AngleMode = "DEG") -> sp.Tuple:
    rs, ts = sp.sympify(r), sp.sympify(theta) * _angle_scale(angle_mode)
    return sp.Tuple(sp.simplify(rs * sp.cos(ts)), sp.simplify(rs * sp.sin(ts)))


def _casio_polar_phasor(r: Any, theta: Any, angle_mode: AngleMode = "DEG") -> sp.Expr:
    rs = sp.sympify(r)
    ts = sp.sympify(theta) * _angle_scale(angle_mode)
    return sp.simplify(rs * (sp.cos(ts) + sp.I * sp.sin(ts)))


def _casio_rand() -> sp.Float:
    return sp.Float(round(random.random(), 6))


def _casio_randint(a: Any, b: Any) -> sp.Integer:
    return sp.Integer(random.randint(int(a), int(b)))


def normalize_expression(text: str) -> str:
    """Normalize Casio fx-991EX Unicode symbols & shorthand into clean parseable math."""
    s = text.strip()
    if not s:
        return ""

    # Replace common Unicode math operators
    replacements = [
        ("×", "*"),
        ("·", "*"),
        ("⋅", "*"),
        ("÷", "/"),
        ("−", "-"),
        ("–", "-"),
        ("—", "-"),
        ("π", "pi"),
        ("∞", "oo"),
        ("≤", "<="),
        ("≥", ">="),
        ("≠", "!="),
        ("³√", "cbrt"),
        ("√", "sqrt"),
        ("sin⁻¹", "asin"),
        ("cos⁻¹", "acos"),
        ("tan⁻¹", "atan"),
        ("sinh⁻¹", "asinh"),
        ("cosh⁻¹", "acosh"),
        ("tanh⁻¹", "atanh"),
        ("×10^", "*10**"),
        ("×10", "*10**"),
        ("Ran#", "Ran()"),
        ("Abs(", "abs("),
    ]
    for old, new in replacements:
        s = s.replace(old, new)

    # Convert Unicode superscripts like x² or (x+1)⁻³ into **(2), **(-3)
    def _replace_sup(match: re.Match[str]) -> str:
        digits = match.group(0).translate(_SUPERSCRIPT_MAP)
        return f"**({digits})"

    s = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻]+", _replace_sup, s)

    # Convert phasor notation r∠θ -> polar(r, θ)
    # Match simple numbers/parens around ∠
    s = re.sub(
        r"(\([^()]+\)|[0-9.]+)\s*∠\s*(-?\([^()]+\)|-?[0-9.]+(?:pi)?)",
        r"polar(\1, \2)",
        s,
    )

    # Convert Casio inline nCr / nPr like 5C2, 10P3 (only between digits)
    s = re.sub(r"(?<![A-Za-z_])(\d+)\s*[Cc]\s*(\d+)(?![A-Za-z_])", r"nCr(\1, \2)", s)
    s = re.sub(r"(?<![A-Za-z_])(\d+)\s*[Pp]\s*(\d+)(?![A-Za-z_])", r"nPr(\1, \2)", s)

    # Convert percentage: 50% -> (50/100)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"(\1/100)", s)

    # Convert degree symbol after number in RAD/general context: 45° -> (45*pi/180) only when explicit ° used
    # Actually convert DMS like 45°30'15" first!
    def _dms_repl(m: re.Match[str]) -> str:
        d = float(m.group(1))
        mins = float(m.group(2) or 0)
        secs = float(m.group(3) or 0)
        sign = -1 if d < 0 else 1
        val = sign * (abs(d) + mins / 60.0 + secs / 3600.0)
        return f"({val})"

    s = re.sub(
        r"(-?\d+(?:\.\d+)?)°\s*(?:(\d+(?:\.\d+)?)[′'])?\s*(?:(\d+(?:\.\d+)?)[″\"])?",
        _dms_repl,
        s,
    )

    # Convert |expr| absolute value bars (non-nested)
    while "|" in s:
        new_s = re.sub(r"\|([^|]+)\|", r"abs(\1)", s, count=1)
        if new_s == s:
            break
        s = new_s

    # Convert log_2(8) -> logb(2, 8)
    s = re.sub(r"\blog_([0-9.]+|[A-Za-z])\s*\(", r"logb(\1, ", s)

    # Convert e^x or e^(x) cleanly -> exp or E^
    s = re.sub(r"\be\^", "E^", s)

    return s


def build_local_dict(
    angle_mode: AngleMode = "RAD",
    variables: dict[str, sp.Expr] | None = None,
    allow_imaginary_i: bool = True,
) -> dict[str, Any]:
    """Construct the SymPy local symbol & function dictionary."""
    local: dict[str, Any] = {
        "pi": sp.pi,
        "e": sp.E,
        "E": sp.E,
        "oo": sp.oo,
        "inf": sp.oo,
        "sqrt": sp.sqrt,
        "cbrt": _casio_cbrt,
        "nroot": _casio_nroot,
        "root": sp.root,
        "ln": sp.log,
        "log": _casio_log,
        "log10": lambda v: sp.log(v, 10),
        "log2": lambda v: sp.log(v, 2),
        "logb": _casio_log_base,
        "exp": sp.exp,
        "abs": sp.Abs,
        "Abs": sp.Abs,
        "sign": sp.sign,
        "floor": sp.floor,
        "ceil": sp.ceiling,
        "round": lambda v: sp.Integer(round(float(sp.N(v)))),
        "sinh": sp.sinh,
        "cosh": sp.cosh,
        "tanh": sp.tanh,
        "asinh": sp.asinh,
        "acosh": sp.acosh,
        "atanh": sp.atanh,
        "factorial": sp.factorial,
        "nCr": _casio_ncr,
        "C": _casio_ncr,
        "comb": _casio_ncr,
        "nPr": _casio_npr,
        "P": _casio_npr,
        "perm": _casio_npr,
        "gcd": sp.gcd,
        "lcm": sp.lcm,
        "mod": sp.Mod,
        "Mod": sp.Mod,
        "Re": sp.re,
        "re": sp.re,
        "Im": sp.im,
        "im": sp.im,
        "conj": sp.conjugate,
        "arg": lambda z: sp.arg(z) / _angle_scale(angle_mode),
        "Pol": lambda x, y: _casio_pol(x, y, angle_mode),
        "Rec": lambda r, t: _casio_rec(r, t, angle_mode),
        "polar": lambda r, t: _casio_polar_phasor(r, t, angle_mode),
        "Ran": _casio_rand,
        "RanInt": _casio_randint,
        "gamma": sp.gamma,
        "erf": sp.erf,
        "Min": sp.Min,
        "Max": sp.Max,
        "x": sp.Symbol("x"),
        "y": sp.Symbol("y"),
        "z": sp.Symbol("z"),
        "t": sp.Symbol("t"),
        "n": sp.Symbol("n"),
        "k": sp.Symbol("k"),
        "s": sp.Symbol("s"),
        "a": sp.Symbol("a"),
        "b": sp.Symbol("b"),
        "c": sp.Symbol("c"),
    }
    local.update(_make_trig_dict(angle_mode))
    if allow_imaginary_i:
        local["i"] = sp.I
        local["I"] = sp.I
        local["j"] = sp.I

    if variables:
        for name, val in variables.items():
            if val is not None:
                local[name] = val

    return local


def parse_math(
    text: str,
    angle_mode: AngleMode = "RAD",
    variables: dict[str, sp.Expr] | None = None,
    allow_imaginary_i: bool = True,
) -> sp.Expr:
    """Parse a math expression string into a SymPy Expr."""
    cleaned = normalize_expression(text)
    if not cleaned:
        raise ValueError("Empty expression")
    local_dict = build_local_dict(
        angle_mode=angle_mode,
        variables=variables,
        allow_imaginary_i=allow_imaginary_i,
    )
    try:
        expr = parse_expr(cleaned, local_dict=local_dict, transformations=TRANSFORMATIONS, evaluate=True)
    except Exception as exc:
        raise ValueError(f"Cannot parse '{text}': {exc}") from exc
    return expr


def safe_to_latex(expr: Any) -> str:
    """Convert a SymPy object (or fallback string) safely to clean LaTeX."""
    if isinstance(expr, str):
        return expr
    try:
        return sp.latex(expr)
    except Exception:
        return str(expr)


def try_float(expr: sp.Expr) -> float | None:
    """Return a real finite float if possible, else None."""
    try:
        val = complex(sp.N(expr, 15))
        if abs(val.imag) < 1e-12 and math.isfinite(val.real):
            return val.real
    except Exception:
        pass
    return None

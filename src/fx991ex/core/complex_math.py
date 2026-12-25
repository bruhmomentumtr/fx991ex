"""Complex number engine (Casio fx-991EX Mode 2: CMPLX + roots & Argand data)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import sympy as sp

from .parser import AngleMode, parse_math, safe_to_latex


@dataclass
class ComplexReport:
    z: sp.Expr
    z_latex: str
    real: float
    imag: float
    modulus: float
    modulus_exact: sp.Expr
    arg_rad: float
    arg_deg: float
    conjugate: sp.Expr
    rectangular_str: str
    polar_deg_str: str
    polar_rad_str: str
    euler_latex: str


def analyze_complex(expr_str: str, angle_mode: AngleMode = "DEG") -> ComplexReport:
    z_raw = parse_math(expr_str, angle_mode=angle_mode, allow_imaginary_i=True)
    z = sp.simplify(sp.expand_complex(z_raw))
    cval = complex(sp.N(z, 15))
    re_v = 0.0 if abs(cval.real) < 1e-13 else cval.real
    im_v = 0.0 if abs(cval.imag) < 1e-13 else cval.imag
    mod = math.hypot(re_v, im_v)
    arg_r = math.atan2(im_v, re_v)
    arg_d = math.degrees(arg_r)
    mod_exact = sp.simplify(sp.Abs(z))
    conj = sp.simplify(sp.conjugate(z))

    sign = "+" if im_v >= 0 else "-"
    rect_str = f"{re_v:.8g} {sign} {abs(im_v):.8g}i"
    polar_deg = f"{mod:.8g} ∠ {arg_d:.6g}°"
    polar_rad = f"{mod:.8g} ∠ {arg_r:.6g} rad"
    euler_latex = f"{mod:.6g}\\,e^{{{arg_r:.4g}i}}"

    return ComplexReport(
        z=z,
        z_latex=safe_to_latex(z),
        real=re_v,
        imag=im_v,
        modulus=mod,
        modulus_exact=mod_exact,
        arg_rad=arg_r,
        arg_deg=arg_d,
        conjugate=conj,
        rectangular_str=rect_str,
        polar_deg_str=polar_deg,
        polar_rad_str=polar_rad,
        euler_latex=euler_latex,
    )


def complex_nth_roots(expr_str: str, n: int, angle_mode: AngleMode = "DEG") -> list[tuple[float, float, str]]:
    """Compute all n complex roots of z^(1/n) using De Moivre's theorem."""
    if n < 1 or n > 24:
        raise ValueError("n must be between 1 and 24")
    rep = analyze_complex(expr_str, angle_mode=angle_mode)
    r_root = rep.modulus ** (1.0 / n)
    roots = []
    for k in range(n):
        theta = (rep.arg_rad + 2.0 * math.pi * k) / n
        re_k = r_root * math.cos(theta)
        im_k = r_root * math.sin(theta)
        re_k = 0.0 if abs(re_k) < 1e-12 else re_k
        im_k = 0.0 if abs(im_k) < 1e-12 else im_k
        sign = "+" if im_k >= 0 else "-"
        label = f"w_{k} = {re_k:.6g} {sign} {abs(im_k):.6g}i  ({r_root:.5g} ∠ {math.degrees(theta):.2f}°)"
        roots.append((re_k, im_k, label))
    return roots

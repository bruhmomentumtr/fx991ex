"""Matrix (up to 6x6+) and Vector (2D/3D/nD) linear algebra engine."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import sympy as sp

from ..i18n import get_lang, tr
from .parser import parse_math, safe_to_latex
from .steps import SolutionStep


def _msg(tr_text: str, en_text: str) -> str:
    return tr_text if get_lang() == "tr" else en_text


@dataclass
class MatrixReport:
    matrix: sp.Matrix
    shape: tuple[int, int]
    determinant: sp.Expr | None = None
    trace: sp.Expr | None = None
    rank: int = 0
    transpose: sp.Matrix | None = None
    inverse: sp.Matrix | None = None
    rref: sp.Matrix | None = None
    pivots: tuple[int, ...] = ()
    eigenvalues: dict[sp.Expr, int] = field(default_factory=dict)
    eigenvectors: list[tuple[sp.Expr, int, list[sp.Matrix]]] = field(default_factory=list)
    lu_l: sp.Matrix | None = None
    lu_u: sp.Matrix | None = None
    svd_singular_values: list[float] = field(default_factory=list)
    steps: list[SolutionStep] = field(default_factory=list)
    error: str | None = None


def parse_matrix_grid(rows: list[list[str | float | int]]) -> sp.Matrix:
    parsed = []
    for row in rows:
        parsed.append([parse_math(str(c)) if str(c).strip() else sp.Integer(0) for c in row])
    return sp.Matrix(parsed)


def parse_matrix_text(text: str) -> sp.Matrix:
    """Parse matrix from '[[1,2],[3,4]]' or semicolon/newline rows '1 2; 3 4'."""
    s = text.strip()
    if s.startswith("[["):
        raw = sp.sympify(s)
        return sp.Matrix(raw)
    row_strs = [r.strip() for r in s.replace("\n", ";").split(";") if r.strip()]
    grid = []
    for r in row_strs:
        parts = [p for p in r.replace(",", " ").split() if p]
        grid.append([parse_math(p) for p in parts])
    return sp.Matrix(grid)


def analyze_matrix(M: sp.Matrix, compute_eigen: bool = True) -> MatrixReport:
    report = MatrixReport(
        matrix=M,
        shape=M.shape,
        rank=int(M.rank()),
        transpose=M.T,
    )
    rref_m, pivots = M.rref()
    report.rref = rref_m
    report.pivots = pivots

    steps = [
        SolutionStep(
            title=tr("step_original"),
            explanation=_msg(f"{M.rows}×{M.cols} matris analiz ediliyor.", f"Analyzing {M.rows}×{M.cols} matrix."),
            latex=safe_to_latex(M),
            plain=str(M),
        ),
        SolutionStep(
            title="RREF",
            explanation=_msg(
                f"İndirgenmiş Satır Basamak Biçimi (Rank = {report.rank}, Pivot sütunları = {list(pivots)}).",
                f"Reduced Row Echelon Form (Rank = {report.rank}, Pivot columns = {list(pivots)}).",
            ),
            latex=safe_to_latex(rref_m),
            plain=str(rref_m),
        ),
    ]

    if M.rows == M.cols:
        det = sp.simplify(M.det())
        report.determinant = det
        report.trace = sp.simplify(M.trace())
        steps.append(
            SolutionStep(
                title="Determinant & Trace",
                explanation=_msg("Determinant ve İz (Trace) hesaplandı.", "Computed Determinant and Trace."),
                latex=f"\\det(A) = {safe_to_latex(det)},\\quad \\operatorname{{tr}}(A) = {safe_to_latex(report.trace)}",
                plain=f"det={det}, trace={report.trace}",
            )
        )
        if det != 0:
            inv = sp.simplify(M.inv())
            report.inverse = inv
            steps.append(
                SolutionStep(
                    title=_msg("Ters Matris (A⁻¹)", "Inverse Matrix (A⁻¹)"),
                    explanation=_msg("det(A) ≠ 0 olduğundan ters matris mevcuttur.", "Since det(A) ≠ 0, A⁻¹ exists."),
                    latex=f"A^{{-1}} = {safe_to_latex(inv)}",
                    plain=str(inv),
                )
            )
        try:
            L, U, _ = M.LUdecomposition()
            report.lu_l = L
            report.lu_u = U
        except Exception:
            pass

        if compute_eigen and M.rows <= 4:
            try:
                report.eigenvalues = M.eigenvals()
                report.eigenvectors = M.eigenvects()
                eig_str = ",\\quad ".join(
                    f"\\lambda = {safe_to_latex(val)} \\ (m={mult})"
                    for val, mult in report.eigenvalues.items()
                )
                steps.append(
                    SolutionStep(
                        title=_msg("Özdeğerler", "Eigenvalues"),
                        explanation=_msg("det(A - λI) = 0 karakteristik denkleminin kökleri:", "Roots of characteristic equation det(A - λI) = 0:"),
                        latex=eig_str,
                        plain=str(report.eigenvalues),
                    )
                )
            except Exception:
                pass

    # Numerical SVD singular values via NumPy if numeric
    try:
        arr = np.array(M.evalf().tolist(), dtype=float)
        _, sv, _ = np.linalg.svd(arr)
        report.svd_singular_values = [float(x) for x in sv]
    except Exception:
        pass

    report.steps = steps
    return report


def matrix_binary_op(A: sp.Matrix, B: sp.Matrix, op: str) -> sp.Matrix:
    if op == "+":
        return sp.simplify(A + B)
    if op == "-":
        return sp.simplify(A - B)
    if op == "*":
        return sp.simplify(A * B)
    if op == "solve":
        return sp.simplify(A.LUsolve(B))
    raise ValueError(f"Unsupported matrix operation: {op}")


def matrix_power(A: sp.Matrix, n: int) -> sp.Matrix:
    return sp.simplify(A**n)


@dataclass
class VectorReport:
    u: list[sp.Expr]
    v: list[sp.Expr] | None
    norm_u: sp.Expr
    unit_u: list[sp.Expr]
    norm_v: sp.Expr | None = None
    dot: sp.Expr | None = None
    cross: list[sp.Expr] | None = None
    angle_deg: float | None = None
    angle_rad: float | None = None
    projection_u_on_v: list[sp.Expr] | None = None
    distance: sp.Expr | None = None


def analyze_vectors(u_vals: list[str | float], v_vals: list[str | float] | None = None) -> VectorReport:
    u = [parse_math(str(c)) if str(c).strip() else sp.Integer(0) for c in u_vals]
    u_vec = sp.Matrix(u)
    norm_u = sp.simplify(u_vec.norm())
    unit_u = [sp.simplify(c / norm_u) for c in u] if norm_u != 0 else [sp.Integer(0) for _ in u]

    rep = VectorReport(u=u, v=None, norm_u=norm_u, unit_u=unit_u)

    if v_vals is not None and len(v_vals) == len(u):
        v = [parse_math(str(c)) if str(c).strip() else sp.Integer(0) for c in v_vals]
        v_vec = sp.Matrix(v)
        norm_v = sp.simplify(v_vec.norm())
        dot = sp.simplify(u_vec.dot(v_vec))
        dist = sp.simplify((u_vec - v_vec).norm())

        rep.v = v
        rep.norm_v = norm_v
        rep.dot = dot
        rep.distance = dist

        if len(u) == 3:
            cross_m = u_vec.cross(v_vec)
            rep.cross = [sp.simplify(cross_m[i]) for i in range(3)]
        elif len(u) == 2:
            # 2D scalar z-component of cross product
            rep.cross = [sp.Integer(0), sp.Integer(0), sp.simplify(u[0] * v[1] - u[1] * v[0])]

        if norm_u != 0 and norm_v != 0:
            try:
                cos_t = float(sp.N(dot / (norm_u * norm_v)))
                cos_t = max(-1.0, min(1.0, cos_t))
                ang_r = math.acos(cos_t)
                rep.angle_rad = ang_r
                rep.angle_deg = math.degrees(ang_r)
            except Exception:
                pass

        if norm_v != 0:
            scale = sp.simplify(dot / (norm_v**2))
            rep.projection_u_on_v = [sp.simplify(scale * c) for c in v]

    return rep

"""Equation, polynomial, simultaneous linear system, inequality, and ODE solvers."""

from __future__ import annotations

from dataclasses import dataclass, field

import sympy as sp

from ..i18n import get_lang, tr
from .parser import parse_math, safe_to_latex, try_float
from .steps import SolutionStep, steps_for_equation, steps_for_inequality


def _msg(tr_text: str, en_text: str) -> str:
    return tr_text if get_lang() == "tr" else en_text


@dataclass
class SystemSolution:
    variables: list[str]
    solution_map: dict[str, sp.Expr]
    status: str  # "unique", "infinite", "none"
    rref_matrix: sp.Matrix
    steps: list[SolutionStep] = field(default_factory=list)


@dataclass
class PolySolution:
    degree: int
    poly_expr: sp.Expr
    roots: list[sp.Expr]
    roots_numeric: list[str]
    discriminant: sp.Expr | None
    factored: sp.Expr
    extrema: list[tuple[sp.Expr, sp.Expr, str]]
    steps: list[SolutionStep] = field(default_factory=list)


def solve_linear_system_matrix(A_rows: list[list[str | float]], b_vals: list[str | float], var_names: list[str] | None = None) -> SystemSolution:
    """Solve Ax = b with explicit Gauss-Jordan RREF row operation steps."""
    n_eq = len(A_rows)
    n_var = len(A_rows[0]) if n_eq else 0
    if var_names is None:
        default_names = ["x", "y", "z", "w", "u", "v"]
        var_names = default_names[:n_var] if n_var <= 6 else [f"x_{i+1}" for i in range(n_var)]

    M = sp.Matrix([[parse_math(str(c)) if isinstance(c, str) else sp.nsimplify(c) for c in row] for row in A_rows])
    b = sp.Matrix([parse_math(str(v)) if isinstance(v, str) else sp.nsimplify(v) for v in b_vals])
    aug = M.row_join(b)

    steps: list[SolutionStep] = [
        SolutionStep(
            title=tr("step_original"),
            explanation=_msg(
                "Genişletilmiş katsayılar matrisi [A | b] oluşturuldu.",
                "Constructed the augmented coefficient matrix [A | b].",
            ),
            latex=safe_to_latex(aug),
            plain=str(aug),
        )
    ]

    # Perform step-by-step Gauss-Jordan elimination
    work = aug.copy()
    rows, cols = work.shape
    pivot_row = 0
    for col in range(n_var):
        if pivot_row >= rows:
            break
        # Find non-zero pivot
        sel = None
        for r in range(pivot_row, rows):
            if sp.simplify(work[r, col]) != 0:
                sel = r
                break
        if sel is None:
            continue
        if sel != pivot_row:
            work.row_swap(sel, pivot_row)
            steps.append(
                SolutionStep(
                    title=tr("step_row_ops"),
                    explanation=_msg(
                        f"R{pivot_row+1} ↔ R{sel+1} satırlarını yer değiştir.",
                        f"Swap row R{pivot_row+1} ↔ R{sel+1}.",
                    ),
                    latex=safe_to_latex(work),
                    plain=str(work),
                )
            )
        piv = work[pivot_row, col]
        if piv != 1:
            work.row_op(pivot_row, lambda val, _, p=piv: sp.simplify(val / p))
            steps.append(
                SolutionStep(
                    title=tr("step_row_ops"),
                    explanation=_msg(
                        f"R{pivot_row+1} ← R{pivot_row+1} / ({piv}) ile pivotu 1 yap.",
                        f"Scale R{pivot_row+1} ← R{pivot_row+1} / ({piv}) to make pivot 1.",
                    ),
                    latex=safe_to_latex(work),
                    plain=str(work),
                )
            )
        changed = False
        ops_desc = []
        for r in range(rows):
            if r != pivot_row and sp.simplify(work[r, col]) != 0:
                factor = work[r, col]
                work.row_op(r, lambda val, j, f=factor, pr=pivot_row: sp.simplify(val - f * work[pr, j]))
                ops_desc.append(f"R{r+1} ← R{r+1} - ({factor})·R{pivot_row+1}")
                changed = True
        if changed:
            steps.append(
                SolutionStep(
                    title=tr("step_row_ops"),
                    explanation="; ".join(ops_desc),
                    latex=safe_to_latex(work),
                    plain=str(work),
                )
            )
        pivot_row += 1

    # Analyze solution
    syms = [sp.Symbol(name) for name in var_names]
    sol_dict = sp.linsolve((M, b), syms)
    if len(sol_dict) == 0:
        status = "none"
        sol_map: dict[str, sp.Expr] = {}
        steps.append(
            SolutionStep(
                title=tr("step_result"),
                explanation=_msg("Sistem tutarsızdır — çözüm yoktur (∅).", "System is inconsistent — no solution (∅)."),
                latex="\\varnothing",
                plain="No solution",
            )
        )
    else:
        sol_tuple = next(iter(sol_dict))
        sol_map = {name: sp.simplify(val) for name, val in zip(var_names, sol_tuple, strict=False)}
        has_free = any(len(v.free_symbols) > 0 for v in sol_map.values())
        status = "infinite" if has_free else "unique"
        sol_latex = ",\\quad ".join(f"{name} = {safe_to_latex(val)}" for name, val in sol_map.items())
        steps.append(
            SolutionStep(
                title=tr("step_result"),
                explanation=_msg(
                    "Sonsuz çözüm kümesi bulundu." if has_free else "Tekil kesin çözüm bulundu.",
                    "Infinitely many solutions found." if has_free else "Unique exact solution found.",
                ),
                latex=sol_latex,
                plain=", ".join(f"{k} = {v}" for k, v in sol_map.items()),
            )
        )

    return SystemSolution(
        variables=var_names,
        solution_map=sol_map,
        status=status,
        rref_matrix=work,
        steps=steps,
    )


def solve_polynomial(coeffs: list[str | float], var_name: str = "x") -> PolySolution:
    """Solve polynomial a_n x^n + ... + a_0 = 0 (Casio fx-991EX Poly mode, degree 2..6+)."""
    x = sp.Symbol(var_name)
    parsed_coeffs = [parse_math(str(c)) if isinstance(c, str) else sp.nsimplify(c) for c in coeffs]
    # Strip leading zeros
    while len(parsed_coeffs) > 1 and parsed_coeffs[0] == 0:
        parsed_coeffs.pop(0)

    degree = len(parsed_coeffs) - 1
    poly_expr = sum(c * x ** (degree - i) for i, c in enumerate(parsed_coeffs))
    poly_expr = sp.expand(poly_expr)

    roots, steps = steps_for_equation(poly_expr, sp.Integer(0), x)

    # Numeric approximations for all roots (including high-degree where radicals fail)
    roots_numeric: list[str] = []
    if roots:
        for r in roots:
            try:
                cv = complex(sp.N(r, 10))
                if abs(cv.imag) < 1e-10:
                    roots_numeric.append(f"{cv.real:.8g}")
                else:
                    sign = "+" if cv.imag >= 0 else "-"
                    roots_numeric.append(f"{cv.real:.6g} {sign} {abs(cv.imag):.6g}i")
            except Exception:
                roots_numeric.append(str(r))
    else:
        try:
            nroots = sp.Poly(poly_expr, x).nroots()
            for r in nroots:
                roots.append(r)
                cv = complex(r)
                if abs(cv.imag) < 1e-10:
                    roots_numeric.append(f"{cv.real:.8g}")
                else:
                    sign = "+" if cv.imag >= 0 else "-"
                    roots_numeric.append(f"{cv.real:.6g} {sign} {abs(cv.imag):.6g}i")
        except Exception:
            pass

    disc = None
    try:
        if degree >= 2:
            disc = sp.discriminant(sp.Poly(poly_expr, x))
    except Exception:
        pass

    factored = sp.factor(poly_expr)

    # Local extrema (Casio fx-991EX shows vertex / min / max for quadratics & cubics!)
    extrema: list[tuple[sp.Expr, sp.Expr, str]] = []
    if degree >= 2:
        try:
            d1 = sp.diff(poly_expr, x)
            d2 = sp.diff(d1, x)
            crit_pts = sp.solve(sp.Eq(d1, 0), x)
            for cp in crit_pts:
                if cp.is_real:
                    y_val = sp.simplify(poly_expr.subs(x, cp))
                    d2_val = d2.subs(x, cp)
                    kind = "min" if (try_float(d2_val) or 0) > 0 else ("max" if (try_float(d2_val) or 0) < 0 else "inflection")
                    extrema.append((sp.simplify(cp), y_val, kind))
        except Exception:
            pass

    return PolySolution(
        degree=degree,
        poly_expr=poly_expr,
        roots=roots,
        roots_numeric=roots_numeric,
        discriminant=disc,
        factored=factored,
        extrema=extrema,
        steps=steps,
    )


def solve_numeric(expr_str: str, var_name: str = "x", initial_guess: float = 1.0) -> tuple[float, list[SolutionStep]]:
    """Casio SHIFT+SOLVE Newton-Raphson numeric solver."""
    x = sp.Symbol(var_name)
    if "=" in expr_str:
        lhs_s, rhs_s = expr_str.split("=", 1)
        expr = parse_math(lhs_s) - parse_math(rhs_s)
    else:
        expr = parse_math(expr_str)

    root = float(sp.nsolve(expr, x, initial_guess))
    steps = [
        SolutionStep(
            title=tr("step_original"),
            explanation=_msg(
                f"Sayısal çözüm (Newton-Raphson) başlangıç tahmini x₀ = {initial_guess}.",
                f"Numerical solve (Newton-Raphson) with initial guess x₀ = {initial_guess}.",
            ),
            latex=f"{safe_to_latex(expr)} = 0",
            plain=f"{expr} = 0",
        ),
        SolutionStep(
            title=tr("step_result"),
            explanation=_msg("Yakınsayan sayısal kök:", "Converged numerical root:"),
            latex=f"{var_name} \\approx {root:.10g}",
            plain=f"{var_name} ≈ {root:.10g}",
        ),
    ]
    return root, steps


def solve_ode(ode_str: str) -> tuple[sp.Basic, list[SolutionStep]]:
    """Solve ordinary differential equations like y'' + 4*y = 0 or y' = 2*x*y."""
    x = sp.Symbol("x")
    y = sp.Function("y")(x)
    s = ode_str.strip()
    # Replace y''' / y'' / y' with Derivative(y(x), x, ...)
    s = s.replace("y'''", "Derivative(y, x, 3)")
    s = s.replace("y''", "Derivative(y, x, 2)")
    s = s.replace("y'", "Derivative(y, x)")
    s = s.replace("^", "**")

    local = {
        "x": x,
        "y": y,
        "Derivative": sp.Derivative,
        "sin": sp.sin,
        "cos": sp.cos,
        "tan": sp.tan,
        "exp": sp.exp,
        "e": sp.E,
        "E": sp.E,
        "ln": sp.log,
        "log": sp.log,
        "sqrt": sp.sqrt,
        "pi": sp.pi,
    }
    if "=" in s:
        lhs_s, rhs_s = s.split("=", 1)
        lhs = sp.sympify(lhs_s, locals=local)
        rhs = sp.sympify(rhs_s, locals=local)
        eq = sp.Eq(lhs, rhs)
    else:
        eq = sp.Eq(sp.sympify(s, locals=local), 0)

    sol = sp.dsolve(eq, y)
    steps = [
        SolutionStep(
            title=tr("step_original"),
            explanation=_msg("Adi diferansiyel denklem (ODE) tanımlandı.", "Ordinary differential equation (ODE) parsed."),
            latex=safe_to_latex(eq),
            plain=str(eq),
        ),
        SolutionStep(
            title=tr("step_result"),
            explanation=_msg("Genel çözüm (C1, C2 integrasyon sabitleri):", "General solution (C1, C2 integration constants):"),
            latex=safe_to_latex(sol),
            plain=str(sol),
        ),
    ]
    return sol, steps


__all__ = [
    "SystemSolution",
    "PolySolution",
    "solve_linear_system_matrix",
    "solve_polynomial",
    "solve_numeric",
    "solve_ode",
    "steps_for_equation",
    "steps_for_inequality",
]

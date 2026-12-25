"""Calculus & Analysis engine: derivatives, integrals, limits, series, sums, Laplace."""

from __future__ import annotations

from dataclasses import dataclass, field

import sympy as sp

from ..i18n import get_lang, tr
from .parser import parse_math, safe_to_latex, try_float
from .steps import SolutionStep, steps_for_derivative, steps_for_integral, steps_for_limit


def _msg(tr_text: str, en_text: str) -> str:
    return tr_text if get_lang() == "tr" else en_text


@dataclass
class CalculusResult:
    operation: str
    exact: sp.Basic
    exact_latex: str
    decimal_str: str = ""
    steps: list[SolutionStep] = field(default_factory=list)
    plot_expr: sp.Expr | None = None
    plot_secondary: sp.Expr | None = None
    shade_bounds: tuple[float, float] | None = None


def compute_derivative(expr_str: str, var_name: str = "x", order: int = 1, eval_at: str | None = None) -> CalculusResult:
    var = sp.Symbol(var_name)
    expr = parse_math(expr_str, angle_mode="RAD")
    deriv, steps = steps_for_derivative(expr, var, order=order)
    decimal_str = ""
    final_expr = deriv

    if eval_at and eval_at.strip():
        pt = parse_math(eval_at, angle_mode="RAD")
        val = sp.simplify(deriv.subs(var, pt))
        fv = try_float(val)
        decimal_str = f"{fv:.10g}" if fv is not None else str(val)
        steps.append(
            SolutionStep(
                title=tr("step_eval"),
                explanation=_msg(
                    f"Türevde {var_name} = {eval_at} noktasını yerine koyalım.",
                    f"Evaluate the derivative at {var_name} = {eval_at}.",
                ),
                latex=f"f^{{({order})}}({safe_to_latex(pt)}) = {safe_to_latex(val)}",
                plain=f"f^({order})({pt}) = {val}",
            )
        )
        final_expr = val
    else:
        fv = try_float(deriv)
        if fv is not None:
            decimal_str = f"{fv:.10g}"

    return CalculusResult(
        operation="derivative",
        exact=final_expr,
        exact_latex=safe_to_latex(final_expr),
        decimal_str=decimal_str,
        steps=steps,
        plot_expr=expr,
        plot_secondary=deriv,
    )


def compute_integral(
    expr_str: str,
    var_name: str = "x",
    lower_str: str | None = None,
    upper_str: str | None = None,
) -> CalculusResult:
    var = sp.Symbol(var_name)
    expr = parse_math(expr_str, angle_mode="RAD")
    lower = parse_math(lower_str, angle_mode="RAD") if lower_str and lower_str.strip() else None
    upper = parse_math(upper_str, angle_mode="RAD") if upper_str and upper_str.strip() else None

    result, steps = steps_for_integral(expr, var, lower=lower, upper=upper)
    decimal_str = ""
    shade_bounds = None

    if lower is not None and upper is not None:
        fv = try_float(result)
        if fv is None:
            # Numerical fallback for non-elementary definite integrals like exp(-x^2)
            try:
                num_val = float(sp.Integral(expr, (var, lower, upper)).evalf(12))
                decimal_str = f"{num_val:.10g}"
            except Exception:
                decimal_str = ""
        else:
            decimal_str = f"{fv:.10g}"
        a_f, b_f = try_float(lower), try_float(upper)
        if a_f is not None and b_f is not None:
            shade_bounds = (min(a_f, b_f), max(a_f, b_f))

    return CalculusResult(
        operation="integral",
        exact=result,
        exact_latex=safe_to_latex(result) + ("" if lower is not None else " + C"),
        decimal_str=decimal_str,
        steps=steps,
        plot_expr=expr,
        plot_secondary=result if lower is None and not isinstance(result, sp.Integral) else None,
        shade_bounds=shade_bounds,
    )


def compute_limit(expr_str: str, var_name: str = "x", point_str: str = "0", direction: str = "+-") -> CalculusResult:
    var = sp.Symbol(var_name)
    expr = parse_math(expr_str, angle_mode="RAD")
    pt = parse_math(point_str, angle_mode="RAD")
    result, steps = steps_for_limit(expr, var, pt, direction=direction)
    fv = try_float(result)
    return CalculusResult(
        operation="limit",
        exact=result,
        exact_latex=safe_to_latex(result),
        decimal_str=f"{fv:.10g}" if fv is not None else "",
        steps=steps,
        plot_expr=expr,
    )


def compute_taylor_series(expr_str: str, var_name: str = "x", around_str: str = "0", order: int = 6) -> CalculusResult:
    var = sp.Symbol(var_name)
    expr = parse_math(expr_str, angle_mode="RAD")
    x0 = parse_math(around_str, angle_mode="RAD")
    ser = sp.series(expr, var, x0, order)
    poly_approx = ser.removeO()

    steps = [
        SolutionStep(
            title=tr("step_original"),
            explanation=_msg(
                f"{var_name} = {around_str} merkezli {order}. mertebe Taylor serisi açılımı:",
                f"Taylor series expansion around {var_name} = {around_str} up to order {order}:",
            ),
            latex=f"f({var_name}) = {safe_to_latex(expr)}",
            plain=str(expr),
        ),
        SolutionStep(
            title=tr("step_rule_apply"),
            explanation=_msg(
                "Taylor formülü: Σ f⁽ⁿ⁾(x₀)/n! · (x - x₀)ⁿ",
                "Taylor formula: Σ f⁽ⁿ⁾(x₀)/n! · (x - x₀)ⁿ",
            ),
            latex=f"\\sum_{{n=0}}^{{{order-1}}} \\frac{{f^{{(n)}}({safe_to_latex(x0)})}}{{n!}} ({var_name} - {safe_to_latex(x0)})^n",
            plain="sum f^(n)(x0)/n! * (x-x0)^n",
        ),
        SolutionStep(
            title=tr("step_result"),
            explanation=_msg("Seri açılımı:", "Series expansion:"),
            latex=safe_to_latex(ser),
            plain=str(ser),
        ),
    ]
    return CalculusResult(
        operation="taylor",
        exact=ser,
        exact_latex=safe_to_latex(ser),
        steps=steps,
        plot_expr=expr,
        plot_secondary=poly_approx,
    )


def compute_summation_or_product(
    expr_str: str,
    var_name: str = "k",
    lower_str: str = "1",
    upper_str: str = "10",
    is_product: bool = False,
) -> CalculusResult:
    var = sp.Symbol(var_name)
    expr = parse_math(expr_str, angle_mode="RAD")
    low = parse_math(lower_str, angle_mode="RAD")
    high = parse_math(upper_str, angle_mode="RAD")
    op_sym = "\\prod" if is_product else "\\sum"
    result = sp.product(expr, (var, low, high)) if is_product else sp.summation(expr, (var, low, high))
    result = sp.simplify(result)
    fv = try_float(result)

    steps = [
        SolutionStep(
            title=tr("step_original"),
            explanation=_msg(
                "Çarpım (∏) serisini hesaplayalım." if is_product else "Toplam (∑) serisini hesaplayalım.",
                "Evaluate the product (∏)." if is_product else "Evaluate the summation (∑).",
            ),
            latex=f"{op_sym}_{{{var_name}={safe_to_latex(low)}}}^{{{safe_to_latex(high)}}} {safe_to_latex(expr)}",
            plain=f"{'prod' if is_product else 'sum'}({expr}, {var_name}={low}..{high})",
        ),
        SolutionStep(
            title=tr("step_result"),
            explanation=_msg("Kesin sonuç:", "Exact value:"),
            latex=safe_to_latex(result),
            plain=str(result),
        ),
    ]
    return CalculusResult(
        operation="product" if is_product else "summation",
        exact=result,
        exact_latex=safe_to_latex(result),
        decimal_str=f"{fv:.10g}" if fv is not None else "",
        steps=steps,
    )


def compute_laplace(expr_str: str, inverse: bool = False) -> CalculusResult:
    t = sp.Symbol("t", positive=True)
    s = sp.Symbol("s")
    expr = parse_math(expr_str, angle_mode="RAD", variables={"t": t, "s": s})
    if not inverse:
        res = sp.laplace_transform(expr, t, s, noconds=True)
        op_latex = f"\\mathcal{{L}}\\left\\{{{safe_to_latex(expr)}\\right\\}}(s)"
    else:
        res = sp.inverse_laplace_transform(expr, s, t)
        op_latex = f"\\mathcal{{L}}^{{-1}}\\left\\{{{safe_to_latex(expr)}\\right\\}}(t)"
    res = sp.simplify(res)
    steps = [
        SolutionStep(
            title=tr("step_original"),
            explanation=_msg(
                "Ters Laplace dönüşümü:" if inverse else "Laplace dönüşümü:",
                "Inverse Laplace transform:" if inverse else "Laplace transform:",
            ),
            latex=op_latex,
            plain=str(expr),
        ),
        SolutionStep(
            title=tr("step_result"),
            explanation=_msg("Dönüşüm sonucu:", "Transform result:"),
            latex=safe_to_latex(res),
            plain=str(res),
        ),
    ]
    return CalculusResult(
        operation="ilaplace" if inverse else "laplace",
        exact=res,
        exact_latex=safe_to_latex(res),
        steps=steps,
    )


def compute_partial_fractions(expr_str: str, var_name: str = "x") -> CalculusResult:
    var = sp.Symbol(var_name)
    expr = parse_math(expr_str, angle_mode="RAD")
    res = sp.apart(expr, var)
    steps = [
        SolutionStep(
            title=tr("step_original"),
            explanation=_msg("Basit kesirlere ayırma:", "Partial fraction decomposition:"),
            latex=safe_to_latex(expr),
            plain=str(expr),
        ),
        SolutionStep(
            title=tr("step_result"),
            explanation=_msg("Ayrıştırılmış biçim:", "Decomposed form:"),
            latex=safe_to_latex(res),
            plain=str(res),
        ),
    ]
    return CalculusResult(
        operation="apart",
        exact=res,
        exact_latex=safe_to_latex(res),
        steps=steps,
        plot_expr=expr,
    )

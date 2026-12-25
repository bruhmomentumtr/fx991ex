"""Photomath-style step-by-step solution generator for algebra, equations, calculus & limits."""

from __future__ import annotations

from dataclasses import dataclass

import sympy as sp

from ..i18n import get_lang, tr
from .parser import safe_to_latex


@dataclass
class SolutionStep:
    title: str
    explanation: str
    latex: str
    plain: str = ""


def _msg(tr_text: str, en_text: str) -> str:
    return tr_text if get_lang() == "tr" else en_text


def steps_for_equation(lhs: sp.Expr, rhs: sp.Expr, var: sp.Symbol | None = None) -> tuple[list[sp.Expr], list[SolutionStep]]:
    """Solve lhs = rhs and generate clear Photomath-style steps."""
    steps: list[SolutionStep] = []
    eq = sp.Eq(lhs, rhs)
    free = sorted(eq.free_symbols, key=lambda s: (s.name != "x", s.name))
    if var is None:
        var = free[0] if free else sp.Symbol("x")

    steps.append(
        SolutionStep(
            title=tr("step_original"),
            explanation=_msg(
                f"Denklemi {var} bilinmeyenine göre çözelim.",
                f"Let us solve the equation for {var}.",
            ),
            latex=f"{safe_to_latex(lhs)} = {safe_to_latex(rhs)}",
            plain=f"{lhs} = {rhs}",
        )
    )

    diff_expr = sp.simplify(lhs - rhs)
    if rhs != 0:
        steps.append(
            SolutionStep(
                title=tr("step_isolate"),
                explanation=_msg(
                    "Tüm terimleri sol tarafta toplayıp sağ tarafı 0 yapalım.",
                    "Move all terms to the left-hand side so the right-hand side is 0.",
                ),
                latex=f"{safe_to_latex(diff_expr)} = 0",
                plain=f"{diff_expr} = 0",
            )
        )

    # Check if polynomial in var
    poly: sp.Poly | None = None
    try:
        if diff_expr.is_polynomial(var):
            poly = sp.Poly(sp.expand(diff_expr), var)
    except Exception:
        poly = None

    if poly is not None and poly.degree() == 1:
        a, b = poly.all_coeffs()
        steps.append(
            SolutionStep(
                title=tr("step_identify"),
                explanation=_msg(
                    "Bu bir birinci derece (doğrusal) denklemdir: ax + b = 0.",
                    "This is a linear equation of the form ax + b = 0.",
                ),
                latex=f"a = {safe_to_latex(a)},\\quad b = {safe_to_latex(b)}",
                plain=f"a = {a}, b = {b}",
            )
        )
        root = sp.simplify(-b / a)
        steps.append(
            SolutionStep(
                title=tr("step_result"),
                explanation=_msg(
                    "Sabit terimi karşıya atıp katsayıya bölelim.",
                    "Move the constant term and divide by the coefficient.",
                ),
                latex=f"{safe_to_latex(var)} = -\\frac{{{safe_to_latex(b)}}}{{{safe_to_latex(a)}}} = {safe_to_latex(root)}",
                plain=f"{var} = {root}",
            )
        )
        return [root], steps

    if poly is not None and poly.degree() == 2:
        a, b, c = poly.all_coeffs()
        steps.append(
            SolutionStep(
                title=tr("step_identify"),
                explanation=_msg(
                    "İkinci derece (kuadratik) denklem katsayılarını belirleyelim: ax² + bx + c = 0.",
                    "Identify the quadratic coefficients in ax² + bx + c = 0.",
                ),
                latex=f"a = {safe_to_latex(a)},\\quad b = {safe_to_latex(b)},\\quad c = {safe_to_latex(c)}",
                plain=f"a = {a}, b = {b}, c = {c}",
            )
        )

        # Show factorization if clean
        factored = sp.factor(diff_expr)
        if factored != sp.expand(diff_expr):
            steps.append(
                SolutionStep(
                    title=tr("step_factor"),
                    explanation=_msg(
                        "İfade çarpanlarına ayrılabiliyor:",
                        "The expression can be factored:",
                    ),
                    latex=f"{safe_to_latex(factored)} = 0",
                    plain=f"{factored} = 0",
                )
            )

        disc = sp.simplify(b**2 - 4 * a * c)
        disc_note = _msg(
            "Diskriminant Δ = b² - 4ac hesaplanır.",
            "Compute the discriminant Δ = b² - 4ac.",
        )
        if disc.is_real:
            if disc > 0:
                disc_note += " " + _msg("Δ > 0 olduğundan 2 farklı gerçek kök vardır.", "Since Δ > 0, there are 2 distinct real roots.")
            elif disc == 0:
                disc_note += " " + _msg("Δ = 0 olduğundan çakışık tek gerçek kök vardır.", "Since Δ = 0, there is 1 repeated real root.")
            else:
                disc_note += " " + _msg("Δ < 0 olduğundan 2 eşlenik karmaşık kök vardır.", "Since Δ < 0, there are 2 complex conjugate roots.")

        steps.append(
            SolutionStep(
                title=tr("step_discriminant"),
                explanation=disc_note,
                latex=f"\\Delta = ({safe_to_latex(b)})^2 - 4({safe_to_latex(a)})({safe_to_latex(c)}) = {safe_to_latex(disc)}",
                plain=f"Delta = {disc}",
            )
        )

        r1 = sp.simplify((-b + sp.sqrt(disc)) / (2 * a))
        r2 = sp.simplify((-b - sp.sqrt(disc)) / (2 * a))
        steps.append(
            SolutionStep(
                title=tr("step_quadratic_formula"),
                explanation=_msg(
                    "Kök formülünü uygulayalım:",
                    "Apply the quadratic formula:",
                ),
                latex=f"{safe_to_latex(var)} = \\frac{{-({safe_to_latex(b)}) \\pm \\sqrt{{{safe_to_latex(disc)}}}}}{{2({safe_to_latex(a)})}}",
                plain=f"{var} = (-({b}) +/- sqrt({disc})) / (2*({a}))",
            )
        )

        roots = [r1] if sp.simplify(r1 - r2) == 0 else [r1, r2]
        roots_latex = ",\\quad ".join(f"{safe_to_latex(var)}_{{{i+1}}} = {safe_to_latex(r)}" for i, r in enumerate(roots))
        steps.append(
            SolutionStep(
                title=tr("step_result"),
                explanation=_msg("Sadeleştirilmiş kökler:", "Simplified roots:"),
                latex=roots_latex,
                plain=", ".join(f"{var} = {r}" for r in roots),
            )
        )
        return roots, steps

    # Higher degree polynomial or general algebraic / transcendental equation
    factored = sp.factor(diff_expr)
    if factored != diff_expr:
        steps.append(
            SolutionStep(
                title=tr("step_factor"),
                explanation=_msg(
                    "İfadeyi çarpanlarına ayırarak her çarpanı sıfıra eşitleyelim.",
                    "Factor the expression and set each factor equal to zero.",
                ),
                latex=f"{safe_to_latex(factored)} = 0",
                plain=f"{factored} = 0",
            )
        )

    try:
        roots = sp.solve(eq, var)
    except Exception:
        roots = []

    if roots:
        roots_latex = ",\\quad ".join(f"{safe_to_latex(var)}_{{{i+1}}} = {safe_to_latex(r)}" for i, r in enumerate(roots[:8]))
        steps.append(
            SolutionStep(
                title=tr("step_result"),
                explanation=_msg(
                    f"Toplam {len(roots)} çözüm bulundu.",
                    f"Found {len(roots)} solution(s).",
                ),
                latex=roots_latex,
                plain=", ".join(f"{var} = {r}" for r in roots),
            )
        )
    else:
        steps.append(
            SolutionStep(
                title=tr("step_result"),
                explanation=_msg(
                    "Sembolik kapalı form çözüm bulunamadı; sayısal çözüm (nsolve) denenebilir.",
                    "No closed-form symbolic solution found; try numerical solving.",
                ),
                latex=f"{safe_to_latex(diff_expr)} = 0",
                plain=f"{diff_expr} = 0",
            )
        )
    return roots, steps


def steps_for_derivative(expr: sp.Expr, var: sp.Symbol, order: int = 1) -> tuple[sp.Expr, list[SolutionStep]]:
    """Generate Photomath-style differentiation steps."""
    steps: list[SolutionStep] = []
    steps.append(
        SolutionStep(
            title=tr("step_original"),
            explanation=_msg(
                f"Fonksiyonun {var} değişkenine göre {order}. mertebe türevini alalım.",
                f"Differentiate with respect to {var} (order {order}).",
            ),
            latex=f"\\frac{{d^{{{order if order > 1 else ''}}}}}{{d{safe_to_latex(var)}^{{{order if order > 1 else ''}}}}} \\left({safe_to_latex(expr)}\\right)",
            plain=f"d^{order}/d{var}^{order} ({expr})",
        )
    )

    current = expr
    for k in range(1, order + 1):
        # Inspect structure on 1st order or each pass
        if isinstance(current, sp.Add):
            terms = current.as_ordered_terms()
            term_derivs = [sp.diff(t, var) for t in terms]
            steps.append(
                SolutionStep(
                    title=tr("step_rule_apply") + f" ({k}.)" if order > 1 else tr("step_rule_apply"),
                    explanation=_msg(
                        "Toplam/fark kuralı: Her terimin türevini ayrı ayrı alalım.",
                        "Sum/Difference rule: differentiate each term separately.",
                    ),
                    latex=" + ".join(f"\\frac{{d}}{{d{safe_to_latex(var)}}}\\left({safe_to_latex(t)}\\right)" for t in terms),
                    plain=" + ".join(f"d/d{var}({t})" for t in terms),
                )
            )
            raw_res = sum(term_derivs, sp.Integer(0))
            steps.append(
                SolutionStep(
                    title=tr("step_eval"),
                    explanation=_msg("Her terimin türevi hesaplandı.", "Computed derivative of each term."),
                    latex=safe_to_latex(raw_res),
                    plain=str(raw_res),
                )
            )
            current = sp.simplify(raw_res)
        elif isinstance(current, sp.Mul):
            # Split into constant factor and variable-dependent factors
            coeff, dep = current.as_independent(var, as_Add=False)
            factors = sp.Mul.make_args(dep)
            if len(factors) == 2:
                f, g = factors
                df, dg = sp.diff(f, var), sp.diff(g, var)
                coeff_prefix = "" if coeff == 1 else f"{safe_to_latex(coeff)} \\cdot "
                steps.append(
                    SolutionStep(
                        title=tr("step_rule_apply"),
                        explanation=_msg(
                            "Çarpım kuralı: (f · g)' = f'·g + f·g'",
                            "Product rule: (f · g)' = f'·g + f·g'",
                        ),
                        latex=(
                            f"{coeff_prefix}"
                            f"\\left[\\left({safe_to_latex(df)}\\right)\\left({safe_to_latex(g)}\\right)"
                            f" + \\left({safe_to_latex(f)}\\right)\\left({safe_to_latex(dg)}\\right)\\right]"
                        ),
                        plain=f"({df})*({g}) + ({f})*({dg})",
                    )
                )
            elif coeff != 1:
                steps.append(
                    SolutionStep(
                        title=tr("step_rule_apply"),
                        explanation=_msg(
                            "Sabit katsayı türev dışına çıkarılır.",
                            "Factor out the constant multiple before differentiating.",
                        ),
                        latex=f"{safe_to_latex(coeff)} \\cdot \\frac{{d}}{{d{safe_to_latex(var)}}}\\left({safe_to_latex(dep)}\\right)",
                        plain=f"{coeff} * d/d{var}({dep})",
                    )
                )
            current = sp.simplify(sp.diff(current, var))
        elif isinstance(current, sp.Pow):
            base, exp = current.as_base_exp()
            if not exp.has(var) and base == var:
                steps.append(
                    SolutionStep(
                        title=tr("step_rule_apply"),
                        explanation=_msg(
                            "Kuvvet kuralı: d/dx(xⁿ) = n · xⁿ⁻¹",
                            "Power rule: d/dx(xⁿ) = n · xⁿ⁻¹",
                        ),
                        latex=f"{safe_to_latex(exp)} \\cdot {safe_to_latex(var)}^{{{safe_to_latex(exp - 1)}}}",
                        plain=f"{exp} * {var}^({exp - 1})",
                    )
                )
            elif not exp.has(var):
                dbase = sp.diff(base, var)
                steps.append(
                    SolutionStep(
                        title=tr("step_rule_apply"),
                        explanation=_msg(
                            "Zincir kuralı ile kuvvet kuralı: d/dx(uⁿ) = n · uⁿ⁻¹ · u'",
                            "Chain rule with power rule: d/dx(uⁿ) = n · uⁿ⁻¹ · u'",
                        ),
                        latex=f"{safe_to_latex(exp)} \\cdot \\left({safe_to_latex(base)}\\right)^{{{safe_to_latex(exp - 1)}}} \\cdot \\left({safe_to_latex(dbase)}\\right)",
                        plain=f"{exp}*({base})^({exp-1})*({dbase})",
                    )
                )
            current = sp.simplify(sp.diff(current, var))
        else:
            # Function with inner argument (possible chain rule)
            if current.args and current.args[0] != var and current.args[0].has(var):
                inner = current.args[0]
                u = sp.Symbol("u")
                outer = current.func(u)
                d_outer = sp.diff(outer, u).subs(u, inner)
                d_inner = sp.diff(inner, var)
                steps.append(
                    SolutionStep(
                        title=tr("step_rule_apply"),
                        explanation=_msg(
                            "Zincir kuralı: d/dx[f(g(x))] = f'(g(x)) · g'(x)",
                            "Chain rule: d/dx[f(g(x))] = f'(g(x)) · g'(x)",
                        ),
                        latex=f"\\left({safe_to_latex(d_outer)}\\right) \\cdot \\left({safe_to_latex(d_inner)}\\right)",
                        plain=f"({d_outer}) * ({d_inner})",
                    )
                )
            current = sp.simplify(sp.diff(current, var))

    steps.append(
        SolutionStep(
            title=tr("step_result"),
            explanation=_msg("Sadeleştirilmiş türev sonucu:", "Simplified derivative result:"),
            latex=safe_to_latex(current),
            plain=str(current),
        )
    )
    return current, steps


def steps_for_integral(
    expr: sp.Expr,
    var: sp.Symbol,
    lower: sp.Expr | None = None,
    upper: sp.Expr | None = None,
) -> tuple[sp.Expr, list[SolutionStep]]:
    """Generate Photomath-style integration steps (indefinite or definite)."""
    steps: list[SolutionStep] = []
    is_definite = lower is not None and upper is not None

    if is_definite:
        int_latex = f"\\int_{{{safe_to_latex(lower)}}}^{{{safe_to_latex(upper)}}} {safe_to_latex(expr)}\\, d{safe_to_latex(var)}"
    else:
        int_latex = f"\\int {safe_to_latex(expr)}\\, d{safe_to_latex(var)}"

    steps.append(
        SolutionStep(
            title=tr("step_original"),
            explanation=_msg(
                "Belirli integrali hesaplayalım." if is_definite else "Belirsiz integrali hesaplayalım.",
                "Evaluate the definite integral." if is_definite else "Evaluate the indefinite integral.",
            ),
            latex=int_latex,
            plain=f"integrate({expr}, {var})",
        )
    )

    if isinstance(expr, sp.Add):
        terms = expr.as_ordered_terms()
        steps.append(
            SolutionStep(
                title=tr("step_rule_apply"),
                explanation=_msg(
                    "İntegralin doğrusallık özelliği ile terimleri ayıralım.",
                    "Use linearity of integration to split terms.",
                ),
                latex=" + ".join(f"\\int {safe_to_latex(t)}\\, d{safe_to_latex(var)}" for t in terms),
                plain=" + ".join(f"int({t})" for t in terms),
            )
        )

    antideriv = sp.integrate(expr, var)
    if not isinstance(antideriv, sp.Integral):
        antideriv_s = sp.simplify(antideriv)
        steps.append(
            SolutionStep(
                title=tr("step_antiderivative"),
                explanation=_msg(
                    "İlkel fonksiyon (belirsiz integral) F(x) bulundu.",
                    "Found the antiderivative F(x).",
                ),
                latex=f"F({safe_to_latex(var)}) = {safe_to_latex(antideriv_s)}" + ("" if is_definite else " + C"),
                plain=f"F({var}) = {antideriv_s}" + ("" if is_definite else " + C"),
            )
        )

    if is_definite:
        result = sp.simplify(sp.integrate(expr, (var, lower, upper)))
        if not isinstance(antideriv, sp.Integral):
            try:
                fb = sp.limit(antideriv, var, upper, dir="-") if upper in (sp.oo, -sp.oo) else antideriv.subs(var, upper)
                fa = sp.limit(antideriv, var, lower, dir="+") if lower in (sp.oo, -sp.oo) else antideriv.subs(var, lower)
                steps.append(
                    SolutionStep(
                        title=tr("step_ftc"),
                        explanation=_msg(
                            "Üst ve alt sınırları ilkel fonksiyonda yerine koyup farkını alalım.",
                            "Substitute upper and lower bounds into F(x) and subtract.",
                        ),
                        latex=f"F({safe_to_latex(upper)}) - F({safe_to_latex(lower)}) = \\left({safe_to_latex(fb)}\\right) - \\left({safe_to_latex(fa)}\\right)",
                        plain=f"({fb}) - ({fa})",
                    )
                )
            except Exception:
                pass
        steps.append(
            SolutionStep(
                title=tr("step_result"),
                explanation=_msg("Belirli integralin kesin değeri:", "Exact value of the definite integral:"),
                latex=safe_to_latex(result),
                plain=str(result),
            )
        )
        return result, steps

    final = sp.simplify(antideriv)
    steps.append(
        SolutionStep(
            title=tr("step_result"),
            explanation=_msg("İntegrasyon sabiti C eklenerek sonuç:", "Adding the constant of integration C:"),
            latex=f"{safe_to_latex(final)} + C",
            plain=f"{final} + C",
        )
    )
    return final, steps


def steps_for_limit(expr: sp.Expr, var: sp.Symbol, point: sp.Expr, direction: str = "+-") -> tuple[sp.Expr, list[SolutionStep]]:
    """Generate Photomath-style limit evaluation steps (including L'Hôpital detection)."""
    steps: list[SolutionStep] = []
    dir_sup = "" if direction == "+-" else ("^+" if direction == "+" else "^-")
    lim_latex = f"\\lim_{{{safe_to_latex(var)} \\to {safe_to_latex(point)}{dir_sup}}} {safe_to_latex(expr)}"
    steps.append(
        SolutionStep(
            title=tr("step_original"),
            explanation=_msg("Verilen limiti inceleyelim.", "Evaluate the given limit."),
            latex=lim_latex,
            plain=f"limit({expr}, {var}->{point})",
        )
    )

    # Check direct substitution
    num, den = sp.fraction(sp.together(expr))
    try:
        sub_val = expr.subs(var, point)
        if sub_val not in (sp.nan, sp.zoo) and not sub_val.has(sp.nan, sp.zoo):
            if point not in (sp.oo, -sp.oo):
                steps.append(
                    SolutionStep(
                        title=tr("step_direct_sub"),
                        explanation=_msg(
                            f"{var} = {point} değerini doğrudan yerine koyalım.",
                            f"Substitute {var} = {point} directly.",
                        ),
                        latex=f"{safe_to_latex(sub_val)}",
                        plain=str(sub_val),
                    )
                )
        else:
            # Check 0/0 or oo/oo for L'Hopital
            n0 = sp.limit(num, var, point) if den != 1 else None
            d0 = sp.limit(den, var, point) if den != 1 else None
            if den != 1 and ((n0 == 0 and d0 == 0) or (abs(n0) == sp.oo and abs(d0) == sp.oo)):
                dn = sp.diff(num, var)
                dd = sp.diff(den, var)
                steps.append(
                    SolutionStep(
                        title=tr("step_lhopital"),
                        explanation=_msg(
                            f"{n0}/{d0} belirsizliği oluştu. Pay ve paydanın ayrı ayrı türevini alalım.",
                            f"Indeterminate form {n0}/{d0}. Differentiate numerator and denominator.",
                        ),
                        latex=f"\\lim_{{{safe_to_latex(var)} \\to {safe_to_latex(point)}}} \\frac{{{safe_to_latex(dn)}}}{{{safe_to_latex(dd)}}}",
                        plain=f"limit(({dn})/({dd}), {var}->{point})",
                    )
                )
    except Exception:
        pass

    result = sp.limit(expr, var, point, dir=direction)
    steps.append(
        SolutionStep(
            title=tr("step_result"),
            explanation=_msg("Limit sonucu:", "Limit value:"),
            latex=f"{lim_latex} = {safe_to_latex(result)}",
            plain=str(result),
        )
    )
    return result, steps


def steps_for_inequality(expr_str: str, var: sp.Symbol | None = None) -> tuple[sp.Basic, list[SolutionStep]]:
    """Solve single-variable algebraic inequality with step-by-step explanation."""
    from .parser import normalize_expression, parse_math

    s = normalize_expression(expr_str)
    op = None
    for candidate in ("<=", ">=", "<", ">"):
        if candidate in s:
            op = candidate
            lhs_s, rhs_s = s.split(candidate, 1)
            break
    if op is None:
        raise ValueError("No inequality operator (<, <=, >, >=) found")

    lhs = parse_math(lhs_s)
    rhs = parse_math(rhs_s)
    rel_map = {"<": sp.Lt, "<=": sp.Le, ">": sp.Gt, ">=": sp.Ge}
    rel = rel_map[op](lhs, rhs)
    free = sorted(rel.free_symbols, key=lambda sym: (sym.name != "x", sym.name))
    v = var or (free[0] if free else sp.Symbol("x"))

    steps = [
        SolutionStep(
            title=tr("step_original"),
            explanation=_msg("Eşitsizliği çözelim.", "Solve the inequality."),
            latex=safe_to_latex(rel),
            plain=str(rel),
        )
    ]

    diff = sp.simplify(lhs - rhs)
    factored = sp.factor(diff)
    if factored != diff:
        steps.append(
            SolutionStep(
                title=tr("step_factor"),
                explanation=_msg("Tüm terimleri sola alıp çarpanlarına ayıralım.", "Move terms to the left and factor."),
                latex=f"{safe_to_latex(factored)} {op} 0",
                plain=f"{factored} {op} 0",
            )
        )

    crit = sp.solve(sp.Eq(diff, 0), v)
    if crit:
        steps.append(
            SolutionStep(
                title=tr("step_check_ineq"),
                explanation=_msg(
                    "Kritik noktalar bulunup aralık işaret tablosu incelenir.",
                    "Find critical points and analyze sign intervals.",
                ),
                latex=",\\quad ".join(f"{safe_to_latex(v)} = {safe_to_latex(c)}" for c in crit[:8]),
                plain=", ".join(str(c) for c in crit),
            )
        )

    sol = sp.reduce_inequalities(rel, v)
    sol_set = sol.as_set() if hasattr(sol, "as_set") else sol
    steps.append(
        SolutionStep(
            title=tr("step_result"),
            explanation=_msg("Çözüm kümesi:", "Solution set:"),
            latex=f"{safe_to_latex(v)} \\in {safe_to_latex(sol_set)}",
            plain=f"{v} in {sol_set}",
        )
    )
    return sol_set, steps

"""WolframAlpha-style universal query engine returning Result Pods, Photomath Steps & Plot Specs."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import sympy as sp

from ..i18n import get_lang, tr
from .calculator import ScientificCalculator, format_prime_factors
from .calculus import (
    compute_derivative,
    compute_integral,
    compute_laplace,
    compute_limit,
    compute_partial_fractions,
    compute_summation_or_product,
    compute_taylor_series,
)
from .chemistry import analyze_molar_mass
from .equations import solve_ode, steps_for_equation, steps_for_inequality
from .linear_algebra import analyze_matrix, parse_matrix_text
from .parser import parse_math, safe_to_latex, try_float
from .steps import SolutionStep
from .units import try_parse_unit_query


def _msg(tr_text: str, en_text: str) -> str:
    return tr_text if get_lang() == "tr" else en_text


@dataclass
class ResultPod:
    title: str
    latex: str = ""
    plain: str = ""
    highlight: bool = False
    badge: str = ""


@dataclass
class PlotSpec:
    expressions: list[tuple[sp.Expr, str]] = field(default_factory=list)
    var: sp.Symbol = field(default_factory=lambda: sp.Symbol("x"))
    x_range: tuple[float, float] = (-10.0, 10.0)
    shade_bounds: tuple[float, float] | None = None
    roots: list[float] = field(default_factory=list)
    title: str = ""


@dataclass
class SmartResponse:
    query: str
    category: str
    input_latex: str = ""
    pods: list[ResultPod] = field(default_factory=list)
    steps: list[SolutionStep] = field(default_factory=list)
    plot_spec: PlotSpec | None = None
    summary_text: str = ""
    error: str | None = None


class SmartSolver:
    """Universal query dispatcher combining Casio fx-991EX + Photomath + WolframAlpha."""

    def __init__(self, calculator: ScientificCalculator) -> None:
        self.calc = calculator

    def solve_query(self, raw_query: str) -> SmartResponse:
        q = raw_query.strip()
        if not q:
            return SmartResponse(query="", category="empty", error=_msg("Lütfen bir ifade girin.", "Please enter an expression."))

        try:
            # 1. Unit conversions ("120 km/h to m/s", "100 F to C")
            unit_hit = try_parse_unit_query(q)
            if unit_hit is not None:
                return self._handle_unit(q, unit_hit)

            q_low = q.lower()

            # 2. Chemistry molar mass ("molar mass H2SO4", "mol kütlesi C6H12O6", "chem Ca(OH)2")
            m_chem = re.match(
                r"^(?:molar\s*mass|mol(?:ar)?\s*k[uü]tlesi|chem|kimya)\s+(?:of\s+)?(.+)$",
                q,
                re.IGNORECASE,
            )
            if m_chem:
                return self._handle_chemistry(q, m_chem.group(1).strip())

            # 3. Matrix quick commands (det, inv, rref, eigen, transpose)
            m_mat = re.match(r"^(det|inv|rref|eigen|eigenvalues|transpose)\s+(.+)$", q, re.IGNORECASE)
            if m_mat and ("[" in m_mat.group(2) or ";" in m_mat.group(2)):
                return self._handle_matrix_cmd(q, m_mat.group(1).lower(), m_mat.group(2).strip())

            # 4. Plot command ("plot sin(x), cos(x)" / "grafik x^2 - 4")
            m_plot = re.match(r"^(?:plot|graph|grafik|çiz)\s+(.+)$", q, re.IGNORECASE)
            if m_plot:
                return self._handle_plot(q, m_plot.group(1).strip())

            # 5. ODE ("ode y'' + 4*y = 0", "dsolve ...", or contains y' / y'')
            if re.match(r"^(?:ode|dsolve|diferansiyel)\s+", q_low) or "y'" in q:
                body = re.sub(r"^(?:ode|dsolve|diferansiyel)\s+", "", q, flags=re.IGNORECASE).strip()
                return self._handle_ode(q, body)

            # 6. Laplace / Inverse Laplace
            m_lap = re.match(r"^(ilaplace|invlaplace|laplace)\s+(.+)$", q, re.IGNORECASE)
            if m_lap:
                inv = m_lap.group(1).lower().startswith("i")
                return self._handle_laplace(q, m_lap.group(2).strip(), inverse=inv)

            # 7. Derivative ("diff ...", "derivative of ...", "türev ...", "d/dx ...")
            m_diff = re.match(
                r"^(?:diff|derivative(?:\s+of)?|t[uü]rev(?:i)?|d/d([a-z]))\s+(.+)$",
                q,
                re.IGNORECASE,
            )
            if m_diff:
                var_name = m_diff.group(1) or "x"
                return self._handle_derivative(q, m_diff.group(2).strip(), var_name)

            # 8. Integral ("integrate ...", "int ...", "integral ...")
            m_int = re.match(r"^(?:integrate|integral|int)\s+(.+)$", q, re.IGNORECASE)
            if m_int:
                return self._handle_integral(q, m_int.group(1).strip())

            # 9. Limit ("limit (sin(x))/x as x->0", "lim ...")
            m_lim = re.match(r"^(?:limit|lim)\s+(.+)$", q, re.IGNORECASE)
            if m_lim:
                return self._handle_limit(q, m_lim.group(1).strip())

            # 10. Taylor / Series ("taylor sin(x)", "series exp(x) at 0 order 7")
            m_ser = re.match(r"^(?:taylor|maclaurin|series|seri)\s+(.+)$", q, re.IGNORECASE)
            if m_ser:
                return self._handle_series(q, m_ser.group(1).strip())

            # 11. Summation / Product ("sum k^2 from k=1 to 100")
            m_sum = re.match(r"^(sum|summation|toplam|prod|product|[cç]arp[iı]m)\s+(.+)$", q, re.IGNORECASE)
            if m_sum:
                is_prod = m_sum.group(1).lower().startswith(("prod", "c", "ç"))
                return self._handle_sum_prod(q, m_sum.group(2).strip(), is_product=is_prod)

            # 12. Algebra transforms (factor, expand, simplify, apart/partial fractions)
            m_alg = re.match(
                r"^(factor|[cç]arpanlara\s*ay[iı]r|expand|a[cç]|simplify|sadele[sş]tir|apart|partial\s*fractions?)\s+(.+)$",
                q,
                re.IGNORECASE,
            )
            if m_alg:
                return self._handle_algebra_cmd(q, m_alg.group(1).lower(), m_alg.group(2).strip())

            # 13. Number theory (prime factors, isprime)
            m_nt = re.match(r"^(?:prime\s*factors?|factorint|asal\s*[cç]arpanlar?)\s+(.+)$", q, re.IGNORECASE)
            if m_nt:
                return self._handle_prime_factors(q, m_nt.group(1).strip())

            m_pr = re.match(r"^(?:isprime|asal\s*m[iı])\s+(.+)$", q, re.IGNORECASE)
            if m_pr:
                return self._handle_isprime(q, m_pr.group(1).strip())

            # 14. Inequalities (contains <, >, <=, >=, ≤, ≥)
            if any(op in q for op in ("<=", ">=", "≤", "≥", "<", ">")) and "->" not in q and "=>" not in q:
                return self._handle_inequality(q)

            # 15. Explicit solve or equation containing "=" (and not ":=")
            m_solve = re.match(r"^(?:solve|[cç][oö]z)\s+(.+)$", q, re.IGNORECASE)
            if m_solve:
                return self._handle_equation(q, m_solve.group(1).strip())
            if "=" in q and ":=" not in q and "==" not in q:
                return self._handle_equation(q, q)

            # 16. Default: Casio fx-991EX evaluate + WolframAlpha multi-pod inspection!
            return self._handle_expression(q)

        except Exception as exc:
            return SmartResponse(
                query=q,
                category="error",
                error=str(exc),
            )

    def _handle_unit(self, query: str, hit: tuple[float, str, str, float, str]) -> SmartResponse:
        val, u1, u2, res, cat = hit
        res_str = f"{res:.10g}"
        return SmartResponse(
            query=query,
            category="unit",
            input_latex=f"{val:g}\\,\\text{{{u1}}} \\longrightarrow \\text{{{u2}}}",
            pods=[
                ResultPod(
                    title=tr("exact_result"),
                    latex=f"{val:g}\\,\\text{{{u1}}} = {res_str}\\,\\text{{{u2}}}",
                    plain=f"{val:g} {u1} = {res_str} {u2}",
                    highlight=True,
                    badge=cat,
                )
            ],
            steps=[
                SolutionStep(
                    title=tr("step_convert"),
                    explanation=_msg(f"{cat} kategorisinde birim dönüşümü yapıldı.", f"Converted units in category {cat}."),
                    latex=f"{val:g}\\,\\text{{{u1}}} = {res_str}\\,\\text{{{u2}}}",
                    plain=f"{res_str} {u2}",
                )
            ],
            summary_text=f"{res_str} {u2}",
        )

    def _handle_chemistry(self, query: str, formula: str) -> SmartResponse:
        rep = analyze_molar_mass(formula)
        comp_lines = [
            f"{el}: {cnt} atom ({rep.percentages[el]:.2f}%)"
            for el, cnt in rep.counts.items()
        ]
        pods = [
            ResultPod(
                title=_msg("Mol Kütlesi", "Molar Mass"),
                latex=f"M(\\text{{{formula}}}) = {rep.molar_mass:.4f}\\ \\text{{g/mol}}",
                plain=f"{rep.molar_mass:.4f} g/mol",
                highlight=True,
                badge="Chemistry",
            ),
            ResultPod(
                title=_msg("Element Bileşimi", "Elemental Composition"),
                plain="  |  ".join(comp_lines),
            ),
        ]
        return SmartResponse(
            query=query,
            category="chemistry",
            input_latex=f"\\text{{{formula}}}",
            pods=pods,
            summary_text=f"{rep.molar_mass:.4f} g/mol",
        )

    def _handle_matrix_cmd(self, query: str, cmd: str, body: str) -> SmartResponse:
        M = parse_matrix_text(body)
        rep = analyze_matrix(M)
        pods: list[ResultPod] = []
        if cmd == "det":
            val = rep.determinant
            pods.append(ResultPod("Determinant", latex=f"\\det(A) = {safe_to_latex(val)}", plain=str(val), highlight=True))
            summary = str(val)
        elif cmd == "inv":
            if rep.inverse is None:
                raise ValueError(_msg("Matris tekil (det = 0), tersi yoktur.", "Matrix is singular (det = 0), no inverse."))
            pods.append(ResultPod(_msg("Ters Matris", "Inverse Matrix"), latex=safe_to_latex(rep.inverse), plain=str(rep.inverse), highlight=True))
            summary = str(rep.inverse)
        elif cmd == "rref":
            pods.append(ResultPod("RREF", latex=safe_to_latex(rep.rref), plain=str(rep.rref), highlight=True))
            summary = str(rep.rref)
        elif cmd == "transpose":
            pods.append(ResultPod("Transpose", latex=safe_to_latex(rep.transpose), plain=str(rep.transpose), highlight=True))
            summary = str(rep.transpose)
        else:
            eig_latex = ",\\quad ".join(f"\\lambda = {safe_to_latex(k)} \\ (m={v})" for k, v in rep.eigenvalues.items())
            pods.append(ResultPod(_msg("Özdeğerler", "Eigenvalues"), latex=eig_latex, plain=str(rep.eigenvalues), highlight=True))
            summary = str(rep.eigenvalues)
        return SmartResponse(
            query=query,
            category="matrix",
            input_latex=safe_to_latex(M),
            pods=pods,
            steps=rep.steps,
            summary_text=summary,
        )

    def _handle_plot(self, query: str, body: str) -> SmartResponse:
        parts = [p.strip() for p in body.split(",") if p.strip()]
        exprs = []
        for p in parts:
            e = parse_math(p, angle_mode="RAD")
            exprs.append((e, p))
        x_sym = sp.Symbol("x")
        pods = [
            ResultPod(
                title=tr("graph_preview"),
                latex=",\\quad ".join(f"y = {safe_to_latex(e)}" for e, _ in exprs),
                plain=", ".join(f"y = {lbl}" for _, lbl in exprs),
                highlight=True,
                badge="2D Plot",
            )
        ]
        return SmartResponse(
            query=query,
            category="plot",
            input_latex=",\\ ".join(safe_to_latex(e) for e, _ in exprs),
            pods=pods,
            plot_spec=PlotSpec(expressions=exprs, var=x_sym, title=body),
            summary_text=f"Plot: {body}",
        )

    def _handle_ode(self, query: str, body: str) -> SmartResponse:
        sol, steps = solve_ode(body)
        return SmartResponse(
            query=query,
            category="ode",
            input_latex=steps[0].latex,
            pods=[
                ResultPod(
                    title=_msg("Diferansiyel Denklem Çözümü", "ODE General Solution"),
                    latex=safe_to_latex(sol),
                    plain=str(sol),
                    highlight=True,
                    badge="ODE",
                )
            ],
            steps=steps,
            summary_text=str(sol),
        )

    def _handle_laplace(self, query: str, body: str, inverse: bool) -> SmartResponse:
        res = compute_laplace(body, inverse=inverse)
        return SmartResponse(
            query=query,
            category="calculus",
            input_latex=res.steps[0].latex,
            pods=[
                ResultPod(
                    title=_msg("Ters Laplace Dönüşümü", "Inverse Laplace Transform") if inverse else _msg("Laplace Dönüşümü", "Laplace Transform"),
                    latex=res.exact_latex,
                    plain=str(res.exact),
                    highlight=True,
                    badge="Laplace",
                )
            ],
            steps=res.steps,
            summary_text=str(res.exact),
        )

    def _handle_derivative(self, query: str, body: str, default_var: str = "x") -> SmartResponse:
        # Support optional "wrt t" or ", t"
        var_name = default_var
        m_wrt = re.search(r"(?:wrt|w\.r\.t\.|by)\s+([a-zA-Z])\s*$", body, re.IGNORECASE)
        if m_wrt:
            var_name = m_wrt.group(1)
            body = body[: m_wrt.start()].strip()
        res = compute_derivative(body, var_name=var_name, order=1)
        pods = [
            ResultPod(
                title=_msg("Türev Sonucu", "Derivative"),
                latex=res.exact_latex,
                plain=str(res.exact),
                highlight=True,
                badge=f"d/d{var_name}",
            )
        ]
        plot_spec = None
        if res.plot_expr is not None and len(res.plot_expr.free_symbols) <= 1:
            sym = sp.Symbol(var_name)
            plot_spec = PlotSpec(
                expressions=[(res.plot_expr, f"f({var_name})"), (res.plot_secondary or res.exact, f"f'({var_name})")],
                var=sym,
                title=f"f({var_name}) & f'({var_name})",
            )
        return SmartResponse(
            query=query,
            category="calculus",
            input_latex=res.steps[0].latex,
            pods=pods,
            steps=res.steps,
            plot_spec=plot_spec,
            summary_text=str(res.exact),
        )

    def _handle_integral(self, query: str, body: str) -> SmartResponse:
        # Support "sin(x) from 0 to pi" or "0..pi sin(x)"
        lower_s, upper_s = None, None
        m_from = re.search(r"\bfrom\s+([^\s]+)\s+to\s+([^\s]+)\s*$", body, re.IGNORECASE)
        m_dots = re.match(r"^([^\s]+)\.\.([^\s]+)\s+(.+)$", body)
        if m_from:
            lower_s, upper_s = m_from.group(1), m_from.group(2)
            expr_part = body[: m_from.start()].strip()
        elif m_dots:
            lower_s, upper_s = m_dots.group(1), m_dots.group(2)
            expr_part = m_dots.group(3).strip()
        else:
            expr_part = body

        expr_part = re.sub(r"\bd[a-z]\s*$", "", expr_part).strip()
        res = compute_integral(expr_part, var_name="x", lower_str=lower_s, upper_str=upper_s)
        pods = [
            ResultPod(
                title=_msg("Belirli İntegral", "Definite Integral") if lower_s else _msg("Belirsiz İntegral", "Indefinite Integral"),
                latex=res.exact_latex,
                plain=str(res.exact) + ("" if lower_s else " + C"),
                highlight=True,
                badge="∫ dx",
            )
        ]
        if res.decimal_str:
            pods.append(ResultPod(tr("decimal_approx"), latex=res.decimal_str, plain=res.decimal_str))

        plot_spec = None
        if res.plot_expr is not None and len(res.plot_expr.free_symbols) <= 1:
            exprs = [(res.plot_expr, "f(x)")]
            if res.plot_secondary is not None:
                exprs.append((res.plot_secondary, "F(x)"))
            x_rng = (-10.0, 10.0)
            if res.shade_bounds:
                a, b = res.shade_bounds
                pad = max(1.0, (b - a) * 0.4)
                x_rng = (a - pad, b + pad)
            plot_spec = PlotSpec(expressions=exprs, x_range=x_rng, shade_bounds=res.shade_bounds, title="Integral")

        return SmartResponse(
            query=query,
            category="calculus",
            input_latex=res.steps[0].latex,
            pods=pods,
            steps=res.steps,
            plot_spec=plot_spec,
            summary_text=res.decimal_str or str(res.exact),
        )

    def _handle_limit(self, query: str, body: str) -> SmartResponse:
        # Parse "expr as x->0" or "expr, x->oo"
        var_name, pt_str = "x", "0"
        m = re.search(r"(?:as|,)\s*([a-zA-Z])\s*->\s*([^\s]+)\s*$", body, re.IGNORECASE)
        if m:
            var_name = m.group(1)
            pt_str = m.group(2)
            expr_part = body[: m.start()].strip()
        else:
            expr_part = body
        res = compute_limit(expr_part, var_name=var_name, point_str=pt_str)
        pods = [
            ResultPod(
                title="Limit",
                latex=res.exact_latex,
                plain=str(res.exact),
                highlight=True,
                badge=f"{var_name}→{pt_str}",
            )
        ]
        if res.decimal_str and res.decimal_str != str(res.exact):
            pods.append(ResultPod(tr("decimal_approx"), latex=res.decimal_str, plain=res.decimal_str))
        plot_spec = PlotSpec(expressions=[(res.plot_expr, f"f({var_name})")], var=sp.Symbol(var_name)) if res.plot_expr is not None else None
        return SmartResponse(
            query=query,
            category="calculus",
            input_latex=res.steps[0].latex,
            pods=pods,
            steps=res.steps,
            plot_spec=plot_spec,
            summary_text=str(res.exact),
        )

    def _handle_series(self, query: str, body: str) -> SmartResponse:
        around, order = "0", 6
        m_ord = re.search(r"order\s+(\d+)", body, re.IGNORECASE)
        if m_ord:
            order = int(m_ord.group(1))
            body = body[: m_ord.start()] + body[m_ord.end() :]
        m_at = re.search(r"(?:at|around)\s+([^\s]+)", body, re.IGNORECASE)
        if m_at:
            around = m_at.group(1)
            body = body[: m_at.start()] + body[m_at.end() :]
        res = compute_taylor_series(body.strip(), "x", around, order)
        pods = [ResultPod("Taylor Series", latex=res.exact_latex, plain=str(res.exact), highlight=True, badge=f"O(x^{order})")]
        plot_spec = None
        if res.plot_expr is not None and res.plot_secondary is not None:
            plot_spec = PlotSpec(expressions=[(res.plot_expr, "f(x)"), (res.plot_secondary, "Taylor")], x_range=(-5, 5))
        return SmartResponse(
            query=query,
            category="calculus",
            input_latex=res.steps[0].latex,
            pods=pods,
            steps=res.steps,
            plot_spec=plot_spec,
            summary_text=str(res.exact),
        )

    def _handle_sum_prod(self, query: str, body: str, is_product: bool) -> SmartResponse:
        m = re.search(r"(?:from\s+)?([a-zA-Z])\s*=\s*([^\s]+)\s*(?:to|\.\.)\s*([^\s]+)\s*$", body, re.IGNORECASE)
        if m:
            var_n, lo, hi = m.group(1), m.group(2), m.group(3)
            expr_part = body[: m.start()].strip()
        else:
            var_n, lo, hi, expr_part = "k", "1", "10", body
        res = compute_summation_or_product(expr_part, var_n, lo, hi, is_product=is_product)
        pods = [ResultPod("Product" if is_product else "Summation", latex=res.exact_latex, plain=str(res.exact), highlight=True)]
        if res.decimal_str and res.decimal_str != str(res.exact):
            pods.append(ResultPod(tr("decimal_approx"), latex=res.decimal_str, plain=res.decimal_str))
        return SmartResponse(
            query=query,
            category="calculus",
            input_latex=res.steps[0].latex,
            pods=pods,
            steps=res.steps,
            summary_text=str(res.exact),
        )

    def _handle_algebra_cmd(self, query: str, cmd: str, body: str) -> SmartResponse:
        expr = parse_math(body, angle_mode="RAD")
        if cmd.startswith(("factor", "c", "ç")):
            res = sp.factor(expr)
            label = _msg("Çarpanlara Ayrılmış Biçim", "Factored Form")
        elif cmd.startswith(("expand", "a")):
            if cmd.startswith("apart") or "partial" in cmd:
                c_res = compute_partial_fractions(body)
                return SmartResponse(
                    query=query,
                    category="algebra",
                    input_latex=safe_to_latex(expr),
                    pods=[ResultPod(_msg("Basit Kesirler", "Partial Fractions"), latex=c_res.exact_latex, plain=str(c_res.exact), highlight=True)],
                    steps=c_res.steps,
                    summary_text=str(c_res.exact),
                )
            res = sp.expand(expr)
            label = _msg("Açılmış Biçim", "Expanded Form")
        else:
            res = sp.simplify(expr)
            label = _msg("Sadeleştirilmiş Biçim", "Simplified Form")

        steps = [
            SolutionStep(tr("step_original"), _msg("Girdi ifadesi:", "Input expression:"), safe_to_latex(expr), str(expr)),
            SolutionStep(tr("step_result"), label, safe_to_latex(res), str(res)),
        ]
        plot_spec = PlotSpec(expressions=[(expr, "f(x)")]) if len(expr.free_symbols) == 1 else None
        return SmartResponse(
            query=query,
            category="algebra",
            input_latex=safe_to_latex(expr),
            pods=[ResultPod(label, latex=safe_to_latex(res), plain=str(res), highlight=True, badge="CAS")],
            steps=steps,
            plot_spec=plot_spec,
            summary_text=str(res),
        )

    def _handle_prime_factors(self, query: str, body: str) -> SmartResponse:
        val = int(sp.Integer(parse_math(body)))
        pf = format_prime_factors(val)
        return SmartResponse(
            query=query,
            category="number_theory",
            input_latex=str(val),
            pods=[
                ResultPod(
                    title=_msg("Asal Çarpanlar (FACT)", "Prime Factorization (FACT)"),
                    plain=f"{val} = {pf}",
                    highlight=True,
                    badge="FACT",
                )
            ],
            summary_text=pf,
        )

    def _handle_isprime(self, query: str, body: str) -> SmartResponse:
        val = int(sp.Integer(parse_math(body)))
        ans = sp.isprime(val)
        txt = _msg(f"{val} asal sayıdır ✓", f"{val} is prime ✓") if ans else _msg(f"{val} asal değildir ({format_prime_factors(val)})", f"{val} is composite ({format_prime_factors(val)})")
        return SmartResponse(
            query=query,
            category="number_theory",
            input_latex=str(val),
            pods=[ResultPod(_msg("Asallık Testi", "Primality Test"), plain=txt, highlight=True)],
            summary_text=txt,
        )

    def _handle_inequality(self, query: str) -> SmartResponse:
        sol_set, steps = steps_for_inequality(query)
        return SmartResponse(
            query=query,
            category="inequality",
            input_latex=steps[0].latex,
            pods=[
                ResultPod(
                    title=_msg("Eşitsizlik Çözüm Kümesi", "Inequality Solution Set"),
                    latex=safe_to_latex(sol_set),
                    plain=str(sol_set),
                    highlight=True,
                    badge="Inequality",
                )
            ],
            steps=steps,
            summary_text=str(sol_set),
        )

    def _handle_equation(self, query: str, body: str) -> SmartResponse:
        if "=" in body:
            lhs_s, rhs_s = body.split("=", 1)
            lhs = parse_math(lhs_s, angle_mode="RAD")
            rhs = parse_math(rhs_s, angle_mode="RAD")
        else:
            lhs = parse_math(body, angle_mode="RAD")
            rhs = sp.Integer(0)

        roots, steps = steps_for_equation(lhs, rhs)
        free = sorted((lhs - rhs).free_symbols, key=lambda s: (s.name != "x", s.name))
        var = free[0] if free else sp.Symbol("x")

        pods: list[ResultPod] = []
        if roots:
            roots_latex = ",\\quad ".join(f"{safe_to_latex(var)}_{{{i+1}}} = {safe_to_latex(r)}" for i, r in enumerate(roots[:8]))
            roots_plain = ", ".join(f"{var} = {r}" for r in roots)
            pods.append(
                ResultPod(
                    title=_msg("Çözüm (Kökler)", "Solutions (Roots)"),
                    latex=roots_latex,
                    plain=roots_plain,
                    highlight=True,
                    badge="SOLVE",
                )
            )
            # Decimal approximations
            dec_items = []
            real_roots: list[float] = []
            for r in roots[:8]:
                try:
                    cv = complex(sp.N(r, 10))
                    if abs(cv.imag) < 1e-10:
                        dec_items.append(f"{var} ≈ {cv.real:.8g}")
                        real_roots.append(cv.real)
                    else:
                        sign = "+" if cv.imag >= 0 else "-"
                        dec_items.append(f"{var} ≈ {cv.real:.6g} {sign} {abs(cv.imag):.6g}i")
                except Exception:
                    pass
            if dec_items:
                pods.append(ResultPod(tr("decimal_approx"), plain="  |  ".join(dec_items)))
            plot_spec = None
            if len(free) == 1:
                diff = sp.simplify(lhs - rhs)
                if real_roots:
                    lo, hi = min(real_roots), max(real_roots)
                    pad = max(3.0, (hi - lo) * 0.6)
                    xr = (lo - pad, hi + pad)
                else:
                    xr = (-10.0, 10.0)
                plot_spec = PlotSpec(
                    expressions=[(diff, f"f({var}) = {diff}")],
                    var=var,
                    x_range=xr,
                    roots=real_roots,
                    title=f"{lhs} = {rhs}",
                )
        else:
            pods.append(ResultPod(_msg("Çözüm", "Solutions"), plain=_msg("Kapalı form çözüm bulunamadı.", "No closed-form solution found.")))
            plot_spec = None

        return SmartResponse(
            query=query,
            category="equation",
            input_latex=f"{safe_to_latex(lhs)} = {safe_to_latex(rhs)}",
            pods=pods,
            steps=steps,
            plot_spec=plot_spec,
            summary_text=", ".join(str(r) for r in roots) if roots else "No solution",
        )

    def _handle_expression(self, query: str) -> SmartResponse:
        res = self.calc.evaluate(query, update_ans=True)
        if res.error:
            return SmartResponse(query=query, category="error", error=res.error)

        pods: list[ResultPod] = []
        steps: list[SolutionStep] = []
        plot_spec: PlotSpec | None = None

        if not res.is_symbolic:
            # Numeric Casio fx-991EX result with WolframAlpha multi-representation pods!
            primary_latex = res.exact_latex
            primary_plain = res.exact_str
            pods.append(
                ResultPod(
                    title=tr("exact_result"),
                    latex=primary_latex,
                    plain=primary_plain,
                    highlight=True,
                    badge=self.calc.angle_mode,
                )
            )
            if res.decimal_str and res.decimal_str != res.exact_str:
                pods.append(
                    ResultPod(
                        title=tr("decimal_approx"),
                        latex=res.decimal_str,
                        plain=res.decimal_str,
                        badge=self.calc.number_format,
                    )
                )

            props: list[str] = []
            if res.fraction_str:
                props.append(f"Fraction: {res.fraction_str}")
            if res.mixed_fraction_str:
                props.append(f"Mixed: {res.mixed_fraction_str}")
            if res.prime_factors_str:
                props.append(f"FACT: {res.prime_factors_str}")
            if res.eng_str:
                props.append(f"ENG: {res.eng_str}")
            if res.dms_str:
                props.append(f"DMS: {res.dms_str}")
            if res.polar_str:
                props.append(f"Polar: {res.polar_str}")
            if props:
                pods.append(ResultPod(tr("properties"), plain="   •   ".join(props)))

            steps.append(
                SolutionStep(
                    title=tr("step_eval"),
                    explanation=_msg(
                        f"İfade {self.calc.angle_mode} açı modunda kesin olarak hesaplandı.",
                        f"Evaluated expression exactly in {self.calc.angle_mode} angle mode.",
                    ),
                    latex=f"= {res.exact_latex}",
                    plain=f"= {res.exact_str}",
                )
            )
            summary = res.formatted_str or res.decimal_str or res.exact_str
        else:
            # Symbolic expression (e.g., x^2 - 4, sin(x)*cos(x)) -> WolframAlpha-style automatic dashboard!
            expr = res.expr
            assert expr is not None
            pods.append(
                ResultPod(
                    title=tr("exact_result"),
                    latex=res.exact_latex,
                    plain=res.exact_str,
                    highlight=True,
                    badge="Symbolic",
                )
            )
            factored = sp.factor(expr)
            expanded = sp.expand(expr)
            alts = []
            if factored != expr:
                alts.append(f"\\text{{Factor: }}\\ {safe_to_latex(factored)}")
            if expanded != expr and expanded != factored:
                alts.append(f"\\text{{Expand: }}\\ {safe_to_latex(expanded)}")
            if alts:
                pods.append(ResultPod(tr("alt_forms"), latex="\\qquad ".join(alts), plain=f"Factor: {factored} | Expand: {expanded}"))

            free = sorted(expr.free_symbols, key=lambda s: (s.name != "x", s.name))
            if len(free) == 1:
                v = free[0]
                try:
                    deriv = sp.simplify(sp.diff(expr, v))
                    pods.append(ResultPod(f"d/d{v}", latex=safe_to_latex(deriv), plain=str(deriv)))
                except Exception:
                    pass
                try:
                    integ = sp.integrate(expr, v)
                    if not isinstance(integ, sp.Integral):
                        pods.append(ResultPod(f"∫ d{v}", latex=f"{safe_to_latex(sp.simplify(integ))} + C", plain=f"{integ} + C"))
                except Exception:
                    pass
                real_roots: list[float] = []
                try:
                    rts = sp.solve(sp.Eq(expr, 0), v)
                    if rts:
                        pods.append(
                            ResultPod(
                                _msg("Kökler (f=0)", "Roots (f=0)"),
                                latex=",\\ ".join(f"{safe_to_latex(v)} = {safe_to_latex(r)}" for r in rts[:6]),
                                plain=", ".join(str(r) for r in rts[:6]),
                            )
                        )
                        for r in rts:
                            fv = try_float(r)
                            if fv is not None:
                                real_roots.append(fv)
                except Exception:
                    pass
                plot_spec = PlotSpec(expressions=[(expr, f"f({v})")], var=v, roots=real_roots, title=f"f({v}) = {expr}")

            summary = res.exact_str

        return SmartResponse(
            query=query,
            category="calculate",
            input_latex=res.exact_latex,
            pods=pods,
            steps=steps,
            plot_spec=plot_spec,
            summary_text=summary,
        )

"""Unit tests for parser, scientific calculator, smart solver, and step-by-step engine."""

from __future__ import annotations

import math

import pytest

from fx991ex.core.calculator import ScientificCalculator, format_dms, format_prime_factors
from fx991ex.core.parser import parse_math
from fx991ex.core.smart_solver import SmartSolver


def test_casio_trig_deg_rad_grad() -> None:
    calc = ScientificCalculator()
    calc.angle_mode = "DEG"
    r1 = calc.evaluate("sin(30)")
    assert r1.error is None
    assert r1.exact_str == "1/2"
    assert r1.decimal_str == "0.5"

    r2 = calc.evaluate("asin(0.5)")
    assert math.isclose(float(r2.decimal_str), 30.0, rel_tol=1e-6)

    calc.angle_mode = "RAD"
    r3 = calc.evaluate("sin(pi/6)")
    assert r3.exact_str == "1/2"

    calc.angle_mode = "GRAD"
    r4 = calc.evaluate("sin(100)")
    assert r4.exact_str == "1"


def test_casio_shorthands_and_memory() -> None:
    calc = ScientificCalculator()
    assert calc.evaluate("5C2").exact_str == "10"
    assert calc.evaluate("5P2").exact_str == "20"
    assert calc.evaluate("5!").exact_str == "120"
    assert calc.evaluate("log(1000)").exact_str == "3"
    assert calc.evaluate("log_2(8)").exact_str == "3"
    assert calc.evaluate("50% * 200").exact_str == "100"

    # Memory / STO
    calc.evaluate("42 -> A")
    assert calc.evaluate("A + 8").exact_str == "50"
    calc.memory_add()
    assert calc.evaluate("M").exact_str == "50"


def test_formatters() -> None:
    assert format_prime_factors(360) == "2³ × 3² × 5"
    assert "45° 30′" in format_dms(45.5)


def test_smart_solver_universal_queries() -> None:
    calc = ScientificCalculator()
    solver = SmartSolver(calc)

    # Quadratic with Photomath steps & plot
    r_eq = solver.solve_query("x^2 - 5x + 6 = 0")
    assert r_eq.error is None
    assert r_eq.category == "equation"
    assert len(r_eq.steps) >= 4
    assert r_eq.plot_spec is not None
    assert "2" in r_eq.summary_text and "3" in r_eq.summary_text

    # Derivative (Turkish & English)
    r_diff = solver.solve_query("türev x^3 * sin(x)")
    assert r_diff.error is None
    assert r_diff.category == "calculus"
    assert len(r_diff.steps) >= 2

    # Definite integral
    r_int = solver.solve_query("integrate sin(x) from 0 to pi")
    assert r_int.error is None
    assert r_int.summary_text == "2"
    assert r_int.plot_spec is not None and r_int.plot_spec.shade_bounds == (0.0, pytest.approx(math.pi))

    # Limit (L'Hopital)
    r_lim = solver.solve_query("limit (sin(x))/x as x->0")
    assert r_lim.error is None
    assert r_lim.summary_text == "1"

    # Unit conversion
    r_unit = solver.solve_query("120 km/h to m/s")
    assert r_unit.error is None
    assert r_unit.category == "unit"
    assert "33.333" in r_unit.summary_text

    # Chemistry molar mass
    r_chem = solver.solve_query("molar mass H2SO4")
    assert r_chem.error is None
    assert r_chem.category == "chemistry"
    assert "98.07" in r_chem.summary_text

    # ODE
    r_ode = solver.solve_query("ode y'' + 4*y = 0")
    assert r_ode.error is None
    assert r_ode.category == "ode"
    assert "sin(2*x)" in r_ode.summary_text

    # Inequality
    r_ineq = solver.solve_query("x^2 - 4 <= 0")
    assert r_ineq.error is None
    assert r_ineq.category == "inequality"

    # Matrix quick query
    r_mat = solver.solve_query("det [[1,2],[3,4]]")
    assert r_mat.error is None
    assert r_mat.summary_text == "-2"

    # Implicit multiplication & Unicode
    expr = parse_math("2x² + 3x − 5")
    assert str(expr) == "2*x**2 + 3*x - 5"

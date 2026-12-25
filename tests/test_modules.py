"""Unit tests for linear algebra, equations, calculus, stats, complex, base-N, tools & spreadsheet."""

from __future__ import annotations

import math

import pytest

from fx991ex.core.base_n import bitwise_op, format_base_n, inspect_ieee754, parse_base_int
from fx991ex.core.calculus import (
    compute_laplace,
    compute_partial_fractions,
    compute_summation_or_product,
    compute_taylor_series,
)
from fx991ex.core.chemistry import analyze_molar_mass
from fx991ex.core.complex_math import analyze_complex, complex_nth_roots
from fx991ex.core.constants import CONSTANTS, search_constants
from fx991ex.core.engineering import (
    compound_interest,
    loan_payment,
    ohms_law,
    parallel_resistors,
    rlc_resonance,
)
from fx991ex.core.equations import solve_linear_system_matrix, solve_numeric, solve_polynomial
from fx991ex.core.linear_algebra import analyze_matrix, analyze_vectors, parse_matrix_text
from fx991ex.core.spreadsheet import SpreadsheetEngine
from fx991ex.core.statistics import compute_distribution, compute_one_var_stats, compute_regression
from fx991ex.core.units import convert_unit


def test_linear_algebra_and_systems() -> None:
    M = parse_matrix_text("[[2, 1], [1, 2]]")
    rep = analyze_matrix(M)
    assert rep.determinant == 3
    assert rep.trace == 4
    assert rep.rank == 2
    assert rep.inverse is not None
    assert set(rep.eigenvalues.keys()) == {1, 3}

    vec = analyze_vectors(["1", "0", "0"], ["0", "1", "0"])
    assert vec.dot == 0
    assert vec.cross == [0, 0, 1]
    assert vec.angle_deg == pytest.approx(90.0)

    sys_sol = solve_linear_system_matrix([["2", "1"], ["1", "-1"]], ["5", "1"])
    assert sys_sol.status == "unique"
    assert sys_sol.solution_map["x"] == 2
    assert sys_sol.solution_map["y"] == 1


def test_polynomial_and_calculus_extras() -> None:
    poly = solve_polynomial([1, -6, 11, -6])
    assert set(poly.roots) == {1, 2, 3}
    assert len(poly.extrema) == 2

    root, _ = solve_numeric("cos(x) - x = 0", "x", 0.5)
    assert root == pytest.approx(0.7390851332, rel=1e-6)

    ser = compute_taylor_series("exp(x)", "x", "0", 4)
    assert "x**3/6" in str(ser.exact)

    sm = compute_summation_or_product("k", "k", "1", "100", is_product=False)
    assert sm.exact == 5050

    lap = compute_laplace("exp(-2*t)", inverse=False)
    assert str(lap.exact) == "1/(s + 2)"

    pf = compute_partial_fractions("2/(x^2 - 1)", "x")
    assert "x - 1" in str(pf.exact) and "x + 1" in str(pf.exact)


def test_complex_and_base_n() -> None:
    cm = analyze_complex("3 + 4i")
    assert cm.modulus == pytest.approx(5.0)
    assert cm.arg_deg == pytest.approx(53.13010235, rel=1e-5)
    roots = complex_nth_roots("-1", 2)
    assert len(roots) == 2

    bn = format_base_n(parse_base_int("FF", 16), 8)
    assert bn.signed_value == -1
    assert bn.unsigned_value == 255
    assert bn.hex_str == "0xFF"

    xor_res = bitwise_op(0b1010, 0b1100, "XOR", 8)
    assert xor_res.unsigned_value == 0b0110

    ieee = inspect_ieee754(1.0, double_precision=False)
    assert ieee.hex_repr == "0x3F800000"


def test_statistics_and_distributions() -> None:
    st = compute_one_var_stats([10, 20, 30, 40, 50])
    assert st.mean == pytest.approx(30.0)
    assert st.median == pytest.approx(30.0)

    reg = compute_regression([1, 2, 3, 4], [3, 5, 7, 9], "linear")
    assert reg.r2 == pytest.approx(1.0)
    assert reg.predict(10) == pytest.approx(21.0)

    nd = compute_distribution("normal", {"mu": 0, "sigma": 1}, 0.0, inv_p=0.5)
    assert nd.cdf_lower == pytest.approx(0.5)
    assert nd.inverse_val == pytest.approx(0.0, abs=1e-9)

    bd = compute_distribution("binomial", {"n": 10, "p": 0.5}, 5)
    assert bd.mean == pytest.approx(5.0)


def test_tools_chemistry_engineering_spreadsheet() -> None:
    assert len(CONSTANTS) == 47
    assert any(c.symbol == "h" for c in search_constants("Planck"))

    assert convert_unit(100, "C", "F") == pytest.approx(212.0)
    assert convert_unit(1, "km", "m") == pytest.approx(1000.0)

    water = analyze_molar_mass("H2O")
    assert water.molar_mass == pytest.approx(18.015, rel=1e-3)
    hydrate = analyze_molar_mass("CuSO4·5H2O")
    assert hydrate.molar_mass == pytest.approx(249.68, rel=1e-2)

    ohm = ohms_law(v=12.0, r=100.0)
    assert ohm["I (A)"] == pytest.approx(0.12)
    assert parallel_resistors([100, 100]) == pytest.approx(50.0)
    rlc = rlc_resonance(1e-3, 1e-6)
    assert rlc["f₀ (Hz)"] == pytest.approx(1 / (2 * math.pi * math.sqrt(1e-9)))
    assert compound_interest(1000, 10, 1, 1)["Final Amount"] == pytest.approx(1100.0)
    assert loan_payment(12000, 0, 12)["Monthly Payment"] == pytest.approx(1000.0)

    sheet = SpreadsheetEngine()
    sheet.set_cell(0, 0, "10")
    sheet.set_cell(1, 0, "20")
    sheet.set_cell(2, 0, "=SUM(A1:A2)")
    sheet.set_cell(3, 0, "=AVG(A1:A2)*2")
    vals = sheet.recalculate()
    assert vals[(2, 0)] == pytest.approx(30.0)
    assert vals[(3, 0)] == pytest.approx(30.0)

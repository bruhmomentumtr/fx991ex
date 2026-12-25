"""Unit tests for the 2D Natural Textbook Math AST, navigation, LaTeX parser, and solver integration."""

from __future__ import annotations

from fx991ex.core.calculator import ScientificCalculator
from fx991ex.core.math_ast import MathDocument, parse_latex_to_row
from fx991ex.core.smart_solver import SmartSolver


def test_fraction_typing_and_navigation() -> None:
    doc = MathDocument()
    doc.insert_char("3")
    doc.insert_char("/")  # turns 3 into numerator, cursor moves to denominator
    doc.insert_char("4")
    doc.move_up()  # jump back to numerator
    doc.insert_char("+")
    doc.insert_char("1")
    assert doc.to_latex() == r"\frac{3+1}{4}"
    assert doc.to_query() == "((3+1)/(4))"

    solver = SmartSolver(ScientificCalculator())
    resp = solver.solve_query(doc.to_query())
    assert resp.error is None
    assert resp.summary_text == "1"


def test_templates_solve_end_to_end() -> None:
    solver = SmartSolver(ScientificCalculator())

    # Definite integral: \int_0^\pi sin(x) dx = 2
    doc = MathDocument()
    doc.insert_integral(definite=True)
    doc.insert_char("0")
    doc.move_up()  # upper bound
    doc.insert_char("π")
    doc.move_right()  # into integrand
    doc.insert_func("sin")
    doc.insert_char("x")
    assert r"\int_{0}^{\pi }" in doc.to_latex()
    resp = solver.solve_query(doc.to_query())
    assert resp.error is None
    assert resp.summary_text == "2"

    # Derivative template: d/dx (x^3) = 3x^2
    d2 = MathDocument()
    d2.insert_derivative()
    d2.insert_char("x")
    d2.insert_power("3")
    r2 = solver.solve_query(d2.to_query())
    assert r2.error is None
    assert "3*x**2" in r2.summary_text

    # Summation template: sum_{k=1}^{10} k = 55
    d3 = MathDocument()
    d3.insert_big_op("sum")
    d3.insert_text_chars("10")
    d3.move_right()  # into body
    d3.insert_char("k")
    r3 = solver.solve_query(d3.to_query())
    assert r3.error is None
    assert r3.summary_text == "55"

    # Matrix 2x2 template: det [[2,1],[1,3]] = 5
    d4 = MathDocument()
    d4.insert_matrix(2, 2)
    d4.insert_char("2")
    d4.move_next_slot()
    d4.insert_char("1")
    d4.move_next_slot()
    d4.insert_char("1")
    d4.move_next_slot()
    d4.insert_char("3")
    r4 = solver.solve_query(d4.to_query())
    assert r4.error is None
    assert r4.summary_text == "5"


def test_latex_roundtrip_into_editable_boxes() -> None:
    solver = SmartSolver(ScientificCalculator())

    for latex, expected_sub in [
        (r"x^{2} - 5x + 6 = 0", "3"),
        (r"\frac{x^{2}-1}{x-1} = 5", "4"),
        (r"\lim_{x \to 0} \frac{\sin(x)}{x}", "1"),
        (r"\int_{0}^{\pi} \sin(x)\,dx", "2"),
        (r"\log_{2}(8)", "3"),
        (r"\sqrt[3]{27}", "3"),
    ]:
        row = parse_latex_to_row(latex)
        doc = MathDocument(row)
        resp = solver.solve_query(doc.to_query())
        assert resp.error is None, f"Failed for {latex}: {resp.error}"
        assert expected_sub in resp.summary_text, f"Expected {expected_sub} in {resp.summary_text} for {latex}"

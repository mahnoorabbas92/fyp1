"""Tests for the math engine."""
import time

import pytest
import sympy as sp

from app.math_engine import X, InputError, check_answer, check_step, derivative, parse


@pytest.mark.parametrize("text, expected", [
    ("3x^2", 3 * X**2),
    ("3*x**2", 3 * X**2),
    ("2sin(x)", 2 * sp.sin(X)),
    ("x(x+1)", X * (X + 1)),
    ("(x+1)(x-1)", (X + 1) * (X - 1)),
    ("-x^2", -X**2),
    ("4x^(3/2)", 4 * X**sp.Rational(3, 2)),
    ("sqrt(x) + 1/x^3", sp.sqrt(X) + X**-3),
    ("2.5x", sp.Rational(5, 2) * X),
    ("e^x + ln(x)", sp.exp(X) + sp.log(X)),
    ("pi*x", sp.pi * X),
    ("xsin(x)", X * sp.sin(X)),
    ("dy/dx = 6x + 5", 6 * X + 5),
    ("y' = 6x + 5", 6 * X + 5),
    ("f'(x) = 6x + 5", 6 * X + 5),
])
def test_parse_valid(text, expected):
    assert sp.simplify(parse(text) - expected) == 0


def test_parse_derivative_notation():
    expr = parse("d/dx(x^3) + d/dx(2x)")
    assert sp.simplify(expr.doit() - (3 * X**2 + 2)) == 0


@pytest.mark.parametrize("text, message_part", [
    ("__import__('os').system('ls')", "Unrecognised"),
    ("import os", "Unrecognised symbol"),
    ("x.real", "syntax"),
    ("lambda: 1", "Unrecognised"),
    ("open('f')", "Unrecognised"),
    ("x +* 2", "syntax"),
    ("(x+1", "syntax"),
    ("sin x", "brackets"),
    ("sinx", "brackets"),
    ("sin^2(x)", "sin(x)^2"),
    ("10^10^10", "Exponents"),
    ("x^1000", "Exponents"),
    ("2^200", "Exponents"),
    ("y + 1", "Unrecognised symbol"),
    ("x # comment", "Unrecognised character"),
    ("1/0", "Division by zero"),
    ("dy/dx = ", "after the = sign"),
    ("", "enter a step"),
    ("x+" * 300, "too long"),
    ("1234567890123456 * x", "too long"),
    ("sin(" * 30 + "x" + ")" * 30, "nested too deeply"),
])
def test_parse_rejects(text, message_part):
    with pytest.raises(InputError) as err:
        parse(text)
    assert message_part.lower() in str(err.value).lower()


def test_parse_never_executes_code(tmp_path, monkeypatch):
    marker = tmp_path / "hacked"
    monkeypatch.chdir(tmp_path)
    for attempt in [f"__import__('pathlib').Path('{marker.name}').touch()", "exec('x')", "eval('1')"]:
        with pytest.raises(InputError):
            parse(attempt)
    assert not marker.exists()


@pytest.mark.parametrize("step, reference", [
    ("dy/dx = 6x + 5", "6*x + 5"),
    ("5 + 6x", "6*x + 5"),
    ("d/dx(x^3) + d/dx(2x)", "3*x^2 + 2"),
    ("3x^2 + 2", "d/dx(x^3 + 2x)"),
    ("2x*x", "2*x^2"),
])
def test_step_equivalent(step, reference):
    r = check_step(step, reference)
    assert r.status == "equivalent", r


@pytest.mark.parametrize("step, reference", [
    ("dy/dx = 6x", "6*x + 5"),
    ("3x^3", "3*x^2"),
    ("-2x", "2*x"),
])
def test_step_not_equivalent(step, reference):
    r = check_step(step, reference)
    assert r.status == "not_equivalent", r


@pytest.mark.parametrize("answer, reference", [
    ("2x*cos(x^2)", "2*x*cos(x**2)"),
    ("x^2 + 2x + 1", "(x+1)^2"),
    ("1/(2sqrt(x))", "x^(-1/2)/2"),
    ("-3/x^4", "-3*x^(-4)"),
    ("(3/2)sqrt(x)", "1.5*x^(1/2)"),
])
def test_answer_equivalent_forms(answer, reference):
    r = check_answer(answer, reference)
    assert r.status == "equivalent", r
    assert r.message.startswith("Correct!")


def test_answer_wrong():
    r = check_answer("2x", "2x + 1")
    assert r.status == "not_equivalent"
    assert "not equivalent" in r.message


def test_answer_invalid_input_raises():
    with pytest.raises(InputError):
        check_answer("2x +", "2*x")


@pytest.mark.parametrize("problem, expected", [
    ("x^5", "5x^4"),
    ("3x^4 - 2x + 7", "12x^3 - 2"),
    ("5/x^2", "-10/x^3"),
    ("sqrt(x)", "1/(2sqrt(x))"),
    ("4x^(3/2) + x^(1/3)", "6sqrt(x) + (1/3)x^(-2/3)"),
])
def test_derivative(problem, expected):
    assert sp.simplify(derivative(problem) - parse(expected)) == 0


def test_checks_are_fast():
    start = time.perf_counter()
    for _ in range(5):
        check_answer("12x^3 - 2", "d/dx(3x^4 - 2x + 7)")
    assert (time.perf_counter() - start) / 5 < 1.0

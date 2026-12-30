"""Tests that need no database: first-error trace, worked examples and graph data."""
import json
from pathlib import Path

import sympy as sp

from app.examples import build_trace, example_for
from app.graphing import graph_data, graph_png
from app.math_engine import X, parse
from app.trace import first_error_position, step_roles

PROBLEMS = json.loads((Path(__file__).parent.parent / "app" / "data" / "problems_basic_rules.json").read_text(encoding="utf-8"))


def _steps(*outcomes):
    return [{"kind": "step", "outcome": o} for o in outcomes]


def test_first_error_is_earliest_incorrect_step():
    steps = _steps("correct", "incorrect", "correct", "incorrect")
    assert step_roles(steps) == ["ok", "first_error", "ok", "follow_on_error"]
    assert first_error_position(steps) == 2


def test_no_error_means_no_first_error():
    assert first_error_position(_steps("correct", "incomplete", "uncertain")) is None


def test_uncertain_and_final_answer_are_not_counted_as_errors():
    steps = _steps("uncertain") + [{"kind": "final_answer", "outcome": "incorrect"}]
    assert first_error_position(steps) is None


def test_example_never_uses_the_students_own_problem():
    for problem in PROBLEMS:
        example = example_for(problem)
        assert example is not None and example["trace"]
        assert example["problem_latex"] != problem["latex"]


def test_every_example_ends_with_the_correct_derivative():
    for problem in PROBLEMS:
        last = build_trace(parse(problem["expression"]))[-1]
        assert last["latex"] == r"\frac{dy}{dx} = " + sp.latex(sp.simplify(sp.diff(parse(problem["expression"]), X)))
        assert sp.simplify(sp.diff(parse(problem["expression"]), X) - parse(problem["reference_derivative"])) == 0


def test_graph_data_has_matching_lengths_and_visible_points():
    for problem in PROBLEMS:
        data = graph_data(problem)
        assert len(data["x"]) == len(data["f"]) == len(data["df"])
        assert any(v is not None for v in data["f"]) and any(v is not None for v in data["df"])


def test_graph_leaves_gaps_where_function_is_undefined():
    data = graph_data({"expression": "sqrt(x)", "reference_derivative": "1/(2*sqrt(x))"})
    negatives = [v for x, v in zip(data["x"], data["f"]) if x < 0]
    assert negatives and all(v is None for v in negatives)


def test_graph_png_is_a_png_image():
    png = graph_png(graph_data(PROBLEMS[3]), "y = 4x^3 and its derivative")
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) > 10_000


import pytest

from app.checking import check_problem_answer, check_problem_step
from app.custom_questions import custom_problem
from app.examples import BANK, example_for_expression
from app.math_engine import InputError


def test_example_bank_has_30_traces_ending_in_the_right_derivative():
    assert len(BANK) == 30
    for item in BANK:
        last = build_trace(item["expr"])[-1]["latex"]
        assert last == r"\frac{dy}{dx} = " + sp.latex(sp.simplify(sp.diff(item["expr"], X)))


def test_relevant_example_shares_the_rule_and_is_never_the_same_function():
    example = example_for_expression(parse("x^3*cos(x)"))
    assert "product" in example["rules"]
    assert example["problem_latex"] != r"y = x^{3} \cos{\left(x \right)}"
    assert "quotient" in example_for_expression(parse("(x+1)/(x^2+3)"))["rules"]


@pytest.mark.parametrize("question", ["x^2 sin(x)", "y = (x^2+1)/(x-1)", "f(x) = e^(2x)*cos(x)", "ln(x^2+1)", "2^x"])
def test_custom_question_gets_a_correct_reference_derivative(question):
    problem = custom_problem(question)
    assert problem["id"] < 0 and problem["topic"] == "My question"
    assert sp.simplify(parse(problem["reference_derivative"]) - sp.diff(parse(problem["expression"]), X)) == 0


@pytest.mark.parametrize("question", ["", "5", "abs(x)", "d/dx(x^2)", "__import__('os')", "x+", "x" * 300, "y + 1"])
def test_custom_question_rejects_bad_input(question):
    with pytest.raises(InputError):
        custom_problem(question)


def test_model_is_used_only_for_basic_rules():
    assert custom_problem("3x^4 - 2x + 7")["model_supported"] is True
    assert custom_problem("x^2 sin(x)")["model_supported"] is False


def test_steps_for_a_custom_product_rule_question_are_checked_by_maths():
    problem = custom_problem("x^2 sin(x)")
    assert check_problem_step(problem, "2x sin(x) + x^2 cos(x)")["outcome"] == "correct"
    wrong = check_problem_step(problem, "2x cos(x)")
    assert wrong["outcome"] == "incorrect" and wrong["error_category"] is None and "does not cover" in wrong["message"]
    assert check_problem_answer(problem, "x(2sin(x)+x cos(x))")["outcome"] == "correct"


from app.dependencies import link_step


def _linked(*rows):
    """Rows: (outcome, expression)."""
    saved = []
    for i, (outcome, expression) in enumerate(rows, start=1):
        depends, link = link_step(saved, expression)
        saved.append({"position": i, "kind": "step", "outcome": outcome, "expression": expression,
                      "depends_on": depends, "link_type": link})
    return saved


def test_restating_a_wrong_value_is_a_propagated_error_not_a_new_one():
    steps = _linked(("incorrect", "12*x**3 + 2"), ("incorrect", "2 + 12*x**3"))
    assert step_roles(steps) == ["first_error", "propagated_error"]
    assert steps[1]["link_type"] == "same_value" and steps[1]["depends_on"] == [1]


def test_wrong_step_after_recovering_is_an_independent_error():
    steps = _linked(("incorrect", "12*x**3 + 2"), ("correct", "12*x**3 - 2"), ("incorrect", "12*x**3 + 5"))
    assert step_roles(steps) == ["first_error", "ok", "independent_error"]
    assert steps[2]["link_type"] == "continues" and steps[2]["depends_on"] == [2]


def test_a_single_wrong_step_after_a_correct_one_is_simply_the_first_error():
    assert step_roles(_linked(("correct", "12*x**3 - 2"), ("incorrect", "12*x**3 + 5"))) == ["ok", "first_error"]


def test_different_wrong_value_after_a_wrong_step_may_follow_from_it():
    steps = _linked(("incorrect", "12*x**3 + 2"), ("incorrect", "3*x**3"))
    assert step_roles(steps) == ["first_error", "follow_on_error"]


def test_uncertain_steps_are_never_a_base_for_dependencies():
    steps = _linked(("correct", "12*x**3 - 2"), ("uncertain", "x"), ("correct", "12*x**3 - 2"))
    assert steps[2]["depends_on"] == [1]


def test_first_step_has_no_dependency():
    assert _linked(("correct", "12*x**3 - 2"))[0]["link_type"] == "start"

"""Tests for the trained step classifier and how the checker uses it."""
import pytest

from app import checking, classifier
from app.problem_bank import get_problem
from app.step_features import make_fields

pytestmark = pytest.mark.skipif(classifier.model_info() is None, reason="train the model first: python -m ml.train")


def test_model_is_loaded():
    info = classifier.model_info()
    assert info["version"].startswith("basic-rules-")
    assert 0.5 <= info["threshold"] < 1


def test_every_mistake_has_a_feedback_template():
    labels = set(classifier._bundle["labels"]) - {"correct", "incomplete"}
    assert labels == set(classifier.ERRORS)


@pytest.mark.parametrize("step, mistake", [
    ("12x^4 - 2", "power_exponent"),
    ("3x^3 - 2", "power_coefficient"),
    ("12x^3 - 2 + 7", "constant_term"),
    ("4x^3 - 2", "constant_multiple"),
    ("12x^3 + 2", "sign_error"),
    ("12x^3", "dropped_term"),
])
def test_common_mistakes_are_named(step, mistake):
    r = checking.check_problem_step(get_problem(11), step)
    assert r["outcome"] == "incorrect"
    assert r["error_category"] == mistake, r
    assert r["error_title"] and r["explanation"]
    assert r["message"].startswith("Likely mistake:")
    assert r["checked_by"] == "mathematical rules + model"
    assert r["model_version"] == classifier.model_info()["version"]


def test_sympy_still_decides_correct_steps():
    r = checking.check_problem_step(get_problem(11), "dy/dx = 12x^3 - 2")
    assert r["outcome"] == "correct" and r["error_category"] is None


def test_unsure_model_does_not_guess():
    r = checking.check_problem_step(get_problem(11), "5x^2 + 9")
    assert r["outcome"] == "incorrect"
    assert r["error_category"] is None
    assert "not sure" in r["message"]


def test_final_answer_also_gets_a_mistake_type():
    r = checking.check_problem_answer(get_problem(2), "x^4")
    assert r["outcome"] == "incorrect" and r["error_category"] == "power_coefficient"


def test_falls_back_to_mathematical_rules(monkeypatch):
    monkeypatch.setattr(classifier, "_bundle", None)
    r = checking.check_problem_step(get_problem(11), "12x^4 - 2")
    assert r["outcome"] == "incorrect"
    assert r["checked_by"] == "mathematical rules only"
    assert r["error_category"] is None


def test_features_compare_numbers():
    f = make_fields("3x^4 - 2x + 7", "12*x**3 - 2", "3x^3 - 2")
    assert "coef_matches_question_coef" in f["comparison"]
    assert f["difference"] == "-9*x**3"
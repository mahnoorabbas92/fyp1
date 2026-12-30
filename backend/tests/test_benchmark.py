"""Regression test: the versioned benchmark must keep passing (see ml/evaluate_benchmark.py)."""
from ml.evaluate_benchmark import evaluate


def test_benchmark_has_no_misses():
    result = evaluate()
    assert result["misses"] == []
    assert result["first"][0] == result["first"][1]


def test_benchmark_covers_the_main_case_types():
    tags = set(evaluate()["tags"])
    assert {"equivalent_form", "injected_error", "propagation", "independent", "incomplete"} <= tags

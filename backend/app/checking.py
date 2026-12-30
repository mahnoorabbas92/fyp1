"""Checks a student's step or final answer for one problem."""
import sympy as sp

from app import classifier
from app.math_engine import check_answer, check_step, parse

UNCERTAIN = ("Mathlytic could not reliably check this step. Try writing it in a simpler "
             "or more standard form, or continue to the next step.")
NOT_COVERED = ("Mathlytic's mistake-type model does not cover this kind of problem yet, "
               "so it can only tell you the step is wrong, not which mistake it is.")
INCOMPLETE = "This step is correct so far but not finished. Continue applying the rule or simplifying."


def _is_function_line(text: str) -> bool:
    """True for steps that rewrite the original function first, like 'y = x^(-1)'."""
    if "=" not in text:
        return False
    left = text.split("=")[0].replace(" ", "").lower()
    return left in ("y", "f(x)")


def _result(outcome, message, method, expr, student, prediction=None, use_model=False):
    result = {
        "outcome": outcome,
        "message": message,
        "method": method,
        "checked_by": "mathematical rules",
        "expression": student,
        "latex": sp.latex(expr),
        "error_category": None,
        "error_title": None,
        "explanation": None,
        "confidence": None,
        "model_version": None,
    }
    if not use_model:
        return result
    if prediction is None:
        result["checked_by"] = "mathematical rules only"
        return result

    result["checked_by"] = "mathematical rules + model"
    result["model_version"] = prediction["version"]
    result["confidence"] = prediction["confidence"]
    if outcome == "incorrect":
        if prediction["confident"] and prediction["label"] in classifier.ERRORS:
            title, explanation = classifier.ERRORS[prediction["label"]]
            result.update(error_category=prediction["label"], error_title=title, explanation=explanation,
                          message=f"Likely mistake: {title}. {explanation}")
        else:
            result["message"] = message + " Mathlytic is not sure which kind of mistake this is."
    return result


def check_problem_step(problem: dict, text: str) -> dict:
    expr = parse(text)
    unfinished = expr.has(sp.Derivative)

    if _is_function_line(text):
        result = check_step(text, problem["expression"])
        outcome = {"equivalent": "correct", "not_equivalent": "incorrect"}.get(result.status, "uncertain")
        message = {
            "correct": "This correctly rewrites the function. Now differentiate it.",
            "incorrect": "This is not equal to the original function. Check your rewriting.",
            "uncertain": UNCERTAIN,
        }[outcome]
        return _result(outcome, message, result.method, expr, result.student)

    result = check_step(text, problem["reference_derivative"])
    if result.status == "equivalent":
        outcome, message = ("incomplete", INCOMPLETE) if unfinished else ("correct", "This step is correct.")
    elif result.status == "not_equivalent":
        outcome, message = "incorrect", "This step is not equivalent to the expected result."
    else:
        return _result("uncertain", UNCERTAIN, result.method, expr, result.student)

    supported = problem.get("model_supported", True)
    if not supported and outcome == "incorrect":
        message += " " + NOT_COVERED
    return _result(outcome, message, result.method, expr, result.student,
                   prediction=classifier.predict(problem, text) if supported else None, use_model=supported)


def check_problem_answer(problem: dict, text: str) -> dict:
    expr = parse(text)
    if expr.has(sp.Derivative):
        return _result("incomplete", "Your answer still contains d/dx. Finish differentiating first.",
                       "none", expr, str(expr))
    result = check_answer(text, problem["reference_derivative"])
    outcome = {"equivalent": "correct", "not_equivalent": "incorrect"}.get(result.status, "uncertain")
    if outcome == "uncertain":
        return _result(outcome, UNCERTAIN, result.method, expr, result.student)
    supported = problem.get("model_supported", True)
    message = result.message + (" " + NOT_COVERED if not supported and outcome == "incorrect" else "")
    return _result(outcome, message, result.method, expr, result.student,
                   prediction=classifier.predict(problem, text) if supported else None, use_model=supported)
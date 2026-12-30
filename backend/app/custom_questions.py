"""Questions the student writes on their own."""
import re
import zlib

import sympy as sp

from app.examples import BASIC_RULES, detect_rules
from app.math_engine import X, InputError, _run_with_time_limit, parse
from app.problem_bank import get_problem

MAX_QUESTION_LENGTH = 200
CUSTOM_TOPIC = "My question"


def _text(e: sp.Expr) -> str:
    """Plain text the parser can read back (E -> e, Abs -> abs)."""
    return re.sub(r"\bE\b", "e", sp.sstr(e))


def _strip_label(text: str) -> str:
    """Accept 'y = ...' and 'f(x) = ...' as well as just the function."""
    left, sep, right = text.partition("=")
    if sep and left.replace(" ", "").lower() in ("y", "f(x)"):
        return right
    return text


def custom_problem(question: str) -> dict:
    """Turns the student's question into the same kind of dict the problem bank uses."""
    question = (question or "").strip()
    if not question:
        raise InputError("Please write a question first, for example: x^2 sin(x)")
    if len(question) > MAX_QUESTION_LENGTH:
        raise InputError(f"That question is too long (limit {MAX_QUESTION_LENGTH} characters).")

    expr = parse(_strip_label(question))
    if expr.has(sp.Derivative):
        raise InputError("Write the function itself, not a derivative. For example: x^3 + 2x")
    if not expr.has(X):
        raise InputError("Your question needs the variable x, for example: 3x^2 + 5")
    if expr.has(sp.Abs):
        raise InputError("Absolute-value questions are not supported yet.")

    raw = sp.diff(expr, X)
    simplified = _run_with_time_limit(sp.simplify, raw)
    reference = simplified if simplified is not None else raw
    if reference.has(sp.zoo, sp.nan, sp.oo, sp.I):
        raise InputError("Mathlytic cannot differentiate this function. Try a simpler one.")

    expression, reference_text = _text(expr), _text(reference)
    try:
        parse(expression)
        parse(reference_text)
    except InputError:
        raise InputError("This question is too complex for Mathlytic yet. Try a simpler form.")

    rules = detect_rules(expr)
    return {
        "id": -(zlib.crc32(expression.encode()) % 10**9) - 1,
        "topic": CUSTOM_TOPIC,
        "statement": "Find dy/dx for your function.",
        "expression": expression,
        "latex": rf"y = {sp.latex(expr)}",
        "reference_derivative": reference_text,
        "reference_latex": sp.latex(reference),
        "difficulty": "Custom",
        "estimated_minutes": 0,
        "rules": sorted(rules),
        "model_supported": rules <= BASIC_RULES,
    }


def attempt_problem(attempt) -> dict | None:
    """The problem an attempt belongs to: from the bank, or rebuilt from the question the student wrote."""
    if attempt.question_text:
        try:
            return custom_problem(attempt.question_text)
        except InputError:
            return None
    return get_problem(attempt.problem_id)

"""Turns one (problem, step) pair into the text fields the model reads."""
import sympy as sp

from app.math_engine import X, parse

FIELDS = ["step", "problem", "reference", "difference", "structure", "comparison"]


def _terms(expr) -> int:
    expr = sp.expand(expr)
    return 0 if expr == 0 else len(sp.Add.make_args(expr))


def _power_terms(expr) -> dict | None:
    """{exponent: coefficient} for sums like 3x^4 - 2x + 7, or None if a term is not c*x^k."""
    out = {}
    for t in sp.Add.make_args(sp.expand(expr)):
        if t == 0:
            continue
        c, rest = t.as_coeff_Mul()
        if rest == 1:
            k = sp.Integer(0)
        else:
            base, k = rest.as_base_exp()
            if base != X or not k.is_number:
                return None
        out[k] = out.get(k, 0) + c
    return out


def _comparison(done, reference, problem) -> str:
    student, expected, question = _power_terms(done), _power_terms(reference), _power_terms(problem)
    if student is None or expected is None or question is None:
        return "cmp_unavailable"
    q_coefs = {abs(c) for c in question.values()}
    q_exps = {abs(k) for k in question if k != 0}
    words = set()
    for k in set(student) | set(expected):
        s, e = student.get(k, 0), expected.get(k, 0)
        if s == e:
            continue
        if s == 0:
            words.add("expected_power_missing")
            continue
        if e == 0:
            words.add("extra_power")
        if k in question and k != 0:
            words.add("power_appears_in_question")
        if e != 0 and s == -e:
            words.add("coef_is_negative_of_expected")
        if e != 0 and abs(s) == abs(e):
            words.add("coef_size_matches_expected")
        if abs(s) in q_coefs:
            words.add("coef_matches_question_coef")
        if abs(s) in q_exps:
            words.add("coef_matches_question_exponent")
        if k == 0 and question.get(sp.Integer(0)) is not None and s - e == question[sp.Integer(0)]:
            words.add("constant_matches_question_constant")
    return " ".join(sorted(words)) or "cmp_match"


def make_fields(problem_expression: str, reference_derivative: str, step_text: str) -> dict:
    step = parse(step_text)
    problem = parse(problem_expression)
    reference = parse(reference_derivative)

    unfinished = step.has(sp.Derivative)
    done = step.doit()
    difference = sp.expand(done - reference)

    n_step, n_ref, n_diff = _terms(done), _terms(reference), _terms(difference)
    structure = [f"step_terms_{n_step}", f"ref_terms_{n_ref}", f"diff_terms_{n_diff}"]
    if unfinished:
        structure.append("has_d_dx")
    if n_step < n_ref:
        structure.append("fewer_terms")
    elif n_step > n_ref:
        structure.append("more_terms")
    if difference == 0:
        structure.append("diff_zero")
    elif difference.is_number:
        structure.append("diff_constant")

    return {
        "step": str(sp.expand(step)),
        "problem": str(sp.expand(problem)),
        "reference": str(sp.expand(reference)),
        "difference": str(difference),
        "structure": " ".join(structure),
        "comparison": _comparison(done, reference, problem),
    }

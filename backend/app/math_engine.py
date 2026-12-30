"""Mathlytic math engine: restricted input parser + SymPy equivalence checks."""
from __future__ import annotations

import ast
import math
import random
import re
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from dataclasses import dataclass

import sympy as sp

MAX_LENGTH = 500
MAX_DEPTH = 25
MAX_EXPONENT = 100
MAX_NUMBER_DIGITS = 12
TIME_LIMIT_SECONDS = 2.0
ABS_TOL = 1e-9
REL_TOL = 1e-7
SAMPLE_POINTS = 14

X = sp.Symbol("x", real=True)

FUNCTIONS = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "sec": sp.sec, "csc": sp.csc, "cot": sp.cot,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "arcsin": sp.asin, "arccos": sp.acos, "arctan": sp.atan,
    "exp": sp.exp, "ln": sp.log, "log": sp.log,
    "sqrt": sp.sqrt, "abs": sp.Abs,
    "D": None,
}
NAMES = {"x": X, "pi": sp.pi, "e": sp.E}
KNOWN_WORDS = sorted(set(FUNCTIONS) - {"D"} | set(NAMES), key=len, reverse=True)

TOKEN_RE = re.compile(r"\s*(?:(\d+\.\d*|\.\d+|\d+)|([A-Za-z]+)|(\*\*|[+\-*/^()]))")


class InputError(ValueError):
    """Raised for input the student must fix. str(error) is a message safe to show on screen."""


@dataclass
class CheckResult:
    status: str
    method: str
    message: str
    student: str = ""


def _split_word(word: str) -> list[str]:
    """Split run-together words like 'xsin' -> ['x', 'sin'] using only known words."""
    if word in FUNCTIONS or word in NAMES:
        return [word]
    out, i = [], 0
    while i < len(word):
        for known in KNOWN_WORDS:
            if word.startswith(known, i):
                out.append(known)
                i += len(known)
                break
        else:
            raise InputError(f"Unrecognised symbol ‘{word}’. Please use the input syntax shown in Help.")
    return out


def _tokenize(text: str) -> list[tuple[str, str]]:
    tokens, pos = [], 0
    text = text.rstrip()
    while pos < len(text):
        m = TOKEN_RE.match(text, pos)
        if not m or m.end() == pos:
            bad = text[pos:].strip()[:1]
            raise InputError(f"Unrecognised character ‘{bad}’. Please use the input syntax shown in Help.")
        num, word, op = m.groups()
        if num is not None:
            digits = num.replace(".", "")
            if len(digits) > MAX_NUMBER_DIGITS:
                raise InputError("This number is too long. Please use a shorter number.")
            tokens.append(("num", num))
        elif word is not None:
            tokens.extend(("name", w) for w in _split_word(word))
        else:
            tokens.append(("op", "**" if op == "^" else op))
        pos = m.end()
    return tokens


def _insert_implicit_multiplication(tokens):
    """3x -> 3*x, 2sin(x) -> 2*sin(x), x(x+1) -> x*(x+1), (x+1)(x-1) -> (x+1)*(x-1)."""
    out = []
    for tok in tokens:
        if out:
            prev_kind, prev_val = out[-1]
            prev_ends_value = prev_kind == "num" or (prev_kind == "name" and prev_val in NAMES) or prev_val == ")"
            starts_value = tok[0] in ("num", "name") or tok[1] == "("
            if prev_ends_value and starts_value:
                out.append(("op", "*"))
        out.append(tok)
    return out


def _check_function_syntax(tokens):
    for i, (kind, val) in enumerate(tokens):
        if kind == "name" and val in FUNCTIONS:
            nxt = tokens[i + 1] if i + 1 < len(tokens) else None
            if nxt == ("op", "**"):
                raise InputError(f"Write {val}^2(x) as {val}(x)^2.")
            if nxt != ("op", "("):
                raise InputError(f"Functions need brackets, for example {val}(x).")


def _numeric_value(node):
    """Value of a purely numeric subtree (for exponent limits), or None if it contains x."""
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.UnaryOp):
        v = _numeric_value(node.operand)
        return None if v is None else (-v if isinstance(node.op, ast.USub) else v)
    if isinstance(node, ast.BinOp):
        a, b = _numeric_value(node.left), _numeric_value(node.right)
        if a is None or b is None:
            return None
        try:
            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Mult):
                return a * b
            if isinstance(node.op, ast.Div):
                return a / b if b else math.inf
            if isinstance(node.op, ast.Pow):
                if abs(b) > MAX_EXPONENT:
                    return math.inf
                return math.pow(abs(a), b) if a < 0 else math.pow(a, b)
        except (OverflowError, ValueError):
            return math.inf
    if isinstance(node, ast.Name) and node.id in ("pi", "e"):
        return math.pi if node.id == "pi" else math.e
    return None


def _to_sympy(node, depth=0):
    if depth > MAX_DEPTH:
        raise InputError("This expression is nested too deeply. Please split it into smaller steps.")
    if isinstance(node, ast.Expression):
        return _to_sympy(node.body, depth + 1)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return sp.Integer(node.value) if isinstance(node.value, int) else sp.Rational(str(node.value))
    if isinstance(node, ast.Name):
        if node.id in NAMES:
            return NAMES[node.id]
        raise InputError(f"Unrecognised symbol ‘{node.id}’. Please use the input syntax shown in Help.")
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        v = _to_sympy(node.operand, depth + 1)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)):
        if isinstance(node.op, ast.Pow):
            exp_val = _numeric_value(node.right)
            if exp_val is not None and (math.isinf(exp_val) or abs(exp_val) > MAX_EXPONENT):
                raise InputError(f"Exponents larger than {MAX_EXPONENT} are not supported.")
            base_val = _numeric_value(node.left)
            if base_val is not None and exp_val is not None and math.isinf(_numeric_value(node)):
                raise InputError("This number is too large to work with.")
        a, b = _to_sympy(node.left, depth + 1), _to_sympy(node.right, depth + 1)
        if isinstance(node.op, ast.Add):
            return a + b
        if isinstance(node.op, ast.Sub):
            return a - b
        if isinstance(node.op, ast.Mult):
            return a * b
        if isinstance(node.op, ast.Div):
            if b == 0:
                raise InputError("Division by zero is not allowed.")
            return a / b
        return a ** b
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS:
        if len(node.args) != 1 or node.keywords:
            raise InputError(f"{node.func.id}() takes exactly one input, for example {node.func.id}(x).")
        arg = _to_sympy(node.args[0], depth + 1)
        if node.func.id == "D":
            return sp.Derivative(arg, X)
        return FUNCTIONS[node.func.id](arg)
    raise InputError("This step could not be read. Please use the input syntax shown in Help.")


def parse(text: str) -> sp.Expr:
    """Parse one expression or step safely."""
    if not isinstance(text, str) or not text.strip():
        raise InputError("Please enter a step before checking.")
    if len(text) > MAX_LENGTH:
        raise InputError("This step is too long. Please split it into smaller steps.")
    rhs = text.split("=")[-1]
    if not rhs.strip():
        raise InputError("Please enter an expression after the = sign.")
    rhs = re.sub(r"d\s*/\s*dx\s*\(", "D(", rhs)
    tokens = _insert_implicit_multiplication(_tokenize(rhs))
    _check_function_syntax(tokens)
    cleaned = " ".join(v for _, v in tokens)
    try:
        tree = ast.parse(cleaned, mode="eval")
    except (SyntaxError, RecursionError, MemoryError, ValueError):
        raise InputError("This step has a syntax problem (check brackets and operators).") from None
    return _to_sympy(tree)


def derivative(text: str) -> sp.Expr:
    """Reference derivative d/dx of a problem expression (used when seeding the problem bank)."""
    return sp.simplify(sp.diff(parse(text).doit(), X))


def _value_at(expr, point):
    try:
        v = complex(expr.evalf(subs={X: point}, n=30))
    except (TypeError, ValueError, ZeroDivisionError, OverflowError):
        return None
    if math.isnan(v.real) or math.isinf(v.real) or abs(v.imag) > 1e-12:
        return None
    return v.real


def _equivalent(student: sp.Expr, reference: sp.Expr) -> tuple[str, str]:
    s, r = student.doit(), reference.doit()
    rng = random.Random(42)
    points = [rng.uniform(-5, 5) for _ in range(SAMPLE_POINTS)] + [0.5, 1.5, 2.5, 3.7]
    compared = 0
    for p in points:
        sv, rv = _value_at(s, p), _value_at(r, p)
        if sv is None or rv is None:
            continue
        compared += 1
        if abs(sv - rv) > ABS_TOL + REL_TOL * abs(rv):
            return "not_equivalent", "numerical"
    try:
        if sp.simplify(s - r) == 0:
            return "equivalent", "symbolic"
    except Exception:
        pass
    if compared >= 6:
        return "equivalent", "numerical"
    return "uncertain", "none"


_pool = ThreadPoolExecutor(max_workers=4)


def _run_with_time_limit(fn, *args):
    future = _pool.submit(fn, *args)
    try:
        return future.result(timeout=TIME_LIMIT_SECONDS)
    except FutureTimeout:
        return None


def _check(student_text: str, reference_text: str, ok_msg: str, bad_msg: str) -> CheckResult:
    student = parse(student_text)
    reference = parse(reference_text)
    result = _run_with_time_limit(_equivalent, student, reference)
    if result is None:
        return CheckResult("uncertain", "none", "This step could not be checked in time. Try a simpler form.", str(student))
    status, method = result
    msg = {"equivalent": ok_msg, "not_equivalent": bad_msg}.get(
        status, "Mathlytic could not confirm whether this is equivalent. Try simplifying it.")
    return CheckResult(status, method, msg, str(student))


def check_step(step_text: str, reference: str) -> CheckResult:
    """Is the student's step mathematically equivalent to the expected result?"""
    return _check(step_text, reference, "This step is correct.", "This step is not equivalent to the expected result.")


def check_answer(answer_text: str, reference: str) -> CheckResult:
    """Is the final answer equivalent to the reference answer (any equivalent form)?"""
    return _check(answer_text, reference,
                  "Correct! Your final answer is equivalent to the expected result.",
                  "Your final answer is not equivalent to the expected result.")

"""Worked examples as structured solution traces, picked to match the student's own question."""
import json
from pathlib import Path

import sympy as sp

from app.math_engine import X, parse

BANK_PATH = Path(__file__).parent / "data" / "example_bank.json"
BASIC_RULES = {"constant", "power", "constant multiple", "sum/difference"}
U = sp.Symbol("u")
DIFFICULTY_ORDER = {"Easy": 0, "Medium": 1, "Hard": 2, "Custom": 1}


def _L(e) -> str:
    return sp.latex(e)


def _d(e):
    return sp.diff(e, X)


def _step(latex: str, note: str) -> dict:
    return {"latex": latex, "note": note}


def _ddx(e) -> str:
    return rf"\frac{{d}}{{dx}}\left({_L(e)}\right)"


def detect_rules(expr: sp.Expr) -> set[str]:
    """Names of the differentiation rules needed for expr (used to pick a relevant example)."""
    if not expr.has(X):
        return {"constant"}
    rules: set[str] = set()
    if len(sp.Add.make_args(expr)) > 1:
        rules.add("sum/difference")
    for node in sp.preorder_traversal(expr):
        if isinstance(node, sp.Mul):
            with_x = [a for a in node.args if a.has(X)]
            num, den = sp.fraction(node)
            if den.has(X) and num.has(X):
                rules.add("quotient")
            elif len(with_x) >= 2:
                rules.add("product")
            elif len(with_x) == 1 and len(node.args) > len(with_x) and node.args[0] not in (1, -1) and node.args[0].is_number:
                rules.add("constant multiple")
            elif node.args[0] == -1 and with_x:
                rules.add("constant multiple")
        elif isinstance(node, sp.Pow):
            base, exponent = node.args
            if exponent.has(X):
                rules.add("exponential")
            elif base == X:
                rules.add("power")
            elif base.has(X):
                rules.add("chain")
                rules.add("power")
        elif isinstance(node, (sp.sin, sp.cos, sp.tan, sp.sec, sp.csc, sp.cot)):
            rules.add("trigonometric")
            if node.args[0] != X:
                rules.add("chain")
        elif isinstance(node, (sp.asin, sp.acos, sp.atan)):
            rules.add("inverse trigonometric")
            if node.args[0] != X:
                rules.add("chain")
        elif isinstance(node, sp.exp):
            rules.add("exponential")
            if node.args[0] != X:
                rules.add("chain")
        elif isinstance(node, sp.log):
            rules.add("logarithmic")
            if node.args[0] != X:
                rules.add("chain")
    return rules or {"power"}


_BASIC_FORMULA = {
    sp.sin: "d/dx(sin x) = cos x", sp.cos: "d/dx(cos x) = −sin x", sp.tan: "d/dx(tan x) = sec² x",
    sp.sec: "d/dx(sec x) = sec x tan x", sp.csc: "d/dx(csc x) = −csc x cot x", sp.cot: "d/dx(cot x) = −csc² x",
    sp.exp: "d/dx(eˣ) = eˣ", sp.log: "d/dx(ln x) = 1/x", sp.asin: "d/dx(arcsin x) = 1/√(1−x²)",
    sp.acos: "d/dx(arccos x) = −1/√(1−x²)", sp.atan: "d/dx(arctan x) = 1/(1+x²)",
}


def _is_monomial(e: sp.Expr) -> bool:
    base, exponent = e.as_independent(X)[1].as_base_exp()
    return base == X and exponent.is_number


def _term_trace(t: sp.Expr) -> list[dict]:
    """Steps that differentiate one term and name the rule used."""
    if not t.has(X):
        return [_step(rf"{_ddx(t)} = 0", "The derivative of a constant is 0.")]

    c, rest = t.as_independent(X)
    if c != 1 and rest != 1:
        inner = _term_trace(rest)
        return ([_step(rf"{_ddx(t)} = {_L(c)}\cdot{_ddx(rest)}", "Constant multiple rule: keep the constant and differentiate the rest.")]
                + inner + [_step(rf"{_ddx(t)} = {_L(_d(t))}", "Multiply the constant back in.")])

    num, den = sp.fraction(t)
    if den != 1 and den.has(X) and (num.has(X) or not _is_monomial(den)):
        du, dv = _d(num), _d(den)
        return [
            _step(rf"u = {_L(num)},\quad v = {_L(den)}", "Quotient rule: write the top as u and the bottom as v."),
            _step(rf"u' = {_L(du)},\quad v' = {_L(dv)}", "Differentiate u and v separately."),
            _step(rf"{_ddx(t)} = \frac{{u'v - uv'}}{{v^2}} = {_L(sp.simplify(_d(t)))}", "Quotient rule: (u′v − uv′) / v²."),
        ]

    factors = [f for f in sp.Mul.make_args(t) if f.has(X)]
    if len(factors) >= 2:
        u, v = factors[0], sp.Mul(*factors[1:])
        return [
            _step(rf"u = {_L(u)},\quad v = {_L(v)}", "Product rule: split into two factors u and v."),
            _step(rf"u' = {_L(_d(u))},\quad v' = {_L(_d(v))}", "Differentiate u and v separately."),
            _step(rf"{_ddx(t)} = u'v + uv' = {_L(sp.simplify(_d(t)))}", "Product rule: u′v + uv′."),
        ]

    if isinstance(t, sp.Pow) and not t.exp.has(X):
        base, n = t.args
        if base == X:
            return [_step(rf"{_ddx(t)} = {_L(_d(t))}", "Power rule: d/dx(xⁿ) = n·xⁿ⁻¹.")]
        return [
            _step(rf"u = {_L(base)}", "Chain rule: call the inside u."),
            _step(rf"{_ddx(t)} = {_L(n)}\,u^{{{_L(n - 1)}}}\cdot u' = {_L(sp.simplify(_d(t)))}",
                  "Power rule on the outside, then multiply by the derivative of the inside u′.")]

    if isinstance(t, tuple(_BASIC_FORMULA)) and t.args:
        arg = t.args[0]
        formula = _BASIC_FORMULA[type(t)]
        if arg == X:
            return [_step(rf"{_ddx(t)} = {_L(_d(t))}", f"Standard derivative: {formula}.")]
        outer = sp.diff(type(t)(U), U)
        return [
            _step(rf"u = {_L(arg)}", "Chain rule: call the inside u."),
            _step(rf"{_ddx(t)} = {_L(outer)}\cdot u' = {_L(sp.simplify(_d(t)))}",
                  f"Differentiate the outside ({formula}), then multiply by u′ = {sp.sstr(_d(arg))}.")]

    return [_step(rf"{_ddx(t)} = {_L(_d(t))}", "Differentiate this term.")]


def build_trace(expr: sp.Expr) -> list[dict]:
    """Steps: the function, split into terms if needed, the rule used on each term, then the simplified result."""
    terms = sp.Add.make_args(expr)
    trace = [_step(rf"y = {_L(expr)}", "Start with the function.")]
    if len(terms) > 1:
        split = " + ".join(_ddx(t) for t in terms).replace("+ -", "- ")
        trace.append(_step(rf"\frac{{dy}}{{dx}} = {split}", "Sum/difference rule: differentiate each term separately."))
    for t in terms:
        trace += _term_trace(t)
    trace.append(_step(rf"\frac{{dy}}{{dx}} = {_L(sp.simplify(_d(expr)))}", "Combine the terms. This is the derivative."))
    return trace


def _load_bank() -> list[dict]:
    bank = json.loads(BANK_PATH.read_text(encoding="utf-8"))
    for item in bank:
        item["expr"] = parse(item["expression"])
        item["rules"] = detect_rules(item["expr"])
    return bank


BANK = _load_bank()


def pick_example(expr: sp.Expr, difficulty: str = "Medium") -> dict | None:
    """The bank example sharing the most rules with expr (never the same function), nearest in difficulty."""
    needed = detect_rules(expr)
    candidates = [b for b in BANK if sp.simplify(b["expr"] - expr) != 0]
    if not candidates:
        return None
    level = DIFFICULTY_ORDER.get(difficulty, 1)

    def score(b):
        overlap = len(needed & b["rules"])
        extra = len(b["rules"] - needed)
        return (-overlap, extra, abs(DIFFICULTY_ORDER[b["difficulty"]] - level), b["id"])

    return min(candidates, key=score)


def example_for_expression(expr: sp.Expr, difficulty: str = "Medium") -> dict | None:
    chosen = pick_example(expr, difficulty)
    if chosen is None:
        return None
    return {"problem_latex": rf"y = {_L(chosen['expr'])}", "difficulty": chosen["difficulty"],
            "rules": sorted(chosen["rules"]), "trace": build_trace(chosen["expr"])}


def example_for(problem: dict) -> dict | None:
    return example_for_expression(parse(problem["expression"]), problem.get("difficulty", "Medium"))

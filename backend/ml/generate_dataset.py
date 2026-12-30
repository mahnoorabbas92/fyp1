"""Builds the labelled dataset of differentiation steps for the basic rules."""
import csv
import random
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

import sympy as sp

from app.math_engine import X, parse
from app.problem_bank import list_problems

SEED = 2026
N_PROBLEMS = 700
OUT = Path(__file__).parent / "data" / "steps_basic_rules.csv"

LABELS = ["correct", "incomplete", "power_exponent", "power_coefficient",
          "constant_term", "constant_multiple", "sign_error", "dropped_term"]

EXPONENTS = [2, 3, 4, 5, 6, 7, 8, 1, 1, -1, -2, -3, -4,
             F(1, 2), F(1, 3), F(2, 3), F(3, 2), F(5, 2), F(-1, 2), F(-1, 3), F(4, 3)]
COEFFICIENTS = [1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, F(1, 2), F(1, 3), F(2, 3), F(3, 4)]


def num(q: F) -> str:
    q = F(q)
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


def coef_text(c: F) -> str:
    """Coefficient written in front of x: '', '3', '(2/3)'."""
    if c == 1:
        return ""
    return num(c) if F(c).denominator == 1 else f"({num(c)})"


def power_text(c: F, n: F, rng: random.Random) -> str:
    """One term with a positive coefficient c, written the way a student might."""
    c, n = F(c), F(n)
    if n == 0:
        return num(c)
    if n == 1:
        return f"{coef_text(c)}x"
    if n == F(1, 2) and rng.random() < 0.6:
        return f"{coef_text(c)}sqrt(x)"
    if n == F(-1, 2) and c.denominator == 1 and rng.random() < 0.5:
        return f"{num(c)}/sqrt(x)"
    if n < 0 and n.denominator == 1 and c.denominator == 1 and rng.random() < 0.5:
        k = -n
        return f"{num(c)}/x" if k == 1 else f"{num(c)}/x^{num(k)}"
    exponent = num(n) if n.denominator == 1 and n > 0 else f"({num(n)})"
    return f"{coef_text(c)}x^{exponent}"


def shown_work_text(c: F, n: F) -> str:
    """Derivative of c*x^n with the work shown, e.g. 3*4x^(4-1)."""
    c, n = F(c), F(n)
    lead = f"{num(c)}*" if c != 1 else ""
    times = num(n) if n.denominator == 1 and n > 0 else f"({num(n)})"
    if c.denominator != 1:
        lead = f"({num(c)})*"
    return f"{lead}{times}x^({num(n)}-1)"


def join(parts: list[tuple[int, str]]) -> str:
    """[(sign, text), ...] -> '3x^4 - 2x + 7'"""
    out = ""
    for i, (sign, text) in enumerate(parts):
        if i == 0:
            out = ("-" if sign < 0 else "") + text
        else:
            out += (" - " if sign < 0 else " + ") + text
    return out or "0"


def render(terms, rng) -> str:
    return join([(1 if c > 0 else -1, power_text(abs(c), n, rng)) for c, n in terms])


def derivative_terms(terms):
    return [(c * n, n - 1) for c, n in terms if n != 0]


def prefix(rng) -> str:
    return rng.choice(["", "", "dy/dx = ", "dy/dx = ", "y' = ", "f'(x) = "])


def steps_for(terms, rng) -> list[tuple[str, str]]:
    """Returns [(label, step_text), ...] for a function given as [(coefficient, exponent), ...]."""
    d_terms = derivative_terms(terms)
    out = []

    out.append(("correct", prefix(rng) + render(d_terms, rng)))
    out.append(("correct", prefix(rng) + render(d_terms, rng)))
    shown = [(1 if c > 0 else -1, shown_work_text(abs(c), n)) for c, n in terms if n != 0]
    out.append(("correct", prefix(rng) + join(shown)))
    shuffled = d_terms[:]
    rng.shuffle(shuffled)
    out.append(("correct", prefix(rng) + render(shuffled, rng)))

    all_d = [(1 if c > 0 else -1, f"d/dx({power_text(abs(c), n, rng)})") for c, n in terms]
    out.append(("incomplete", prefix(rng) + join(all_d)))
    if len(terms) >= 2:
        k = rng.randrange(len(terms))
        mixed = []
        for i, (c, n) in enumerate(terms):
            if i == k:
                mixed.append((1 if c > 0 else -1, f"d/dx({power_text(abs(c), n, rng)})"))
            elif n != 0:
                mixed.append((1 if c > 0 else -1, power_text(abs(c * n), n - 1, rng)))
        out.append(("incomplete", prefix(rng) + join(mixed)))
    pulled = [(1 if c > 0 else -1, f"{coef_text(abs(c))}{'*' if abs(c) != 1 else ''}d/dx({power_text(1, n, rng)})")
              for c, n in terms if n != 0]
    if pulled and any(abs(c) != 1 for c, n in terms if n != 0):
        out.append(("incomplete", prefix(rng) + join(pulled)))

    def with_term(i, new_terms):
        """Derivative where term i (of the ORIGINAL function) is replaced by new_terms."""
        result = []
        for j, (c, n) in enumerate(terms):
            if j == i:
                result.extend(new_terms)
            elif n != 0:
                result.append((c * n, n - 1))
        return result

    for i, (c, n) in enumerate(terms):
        if n == 0:
            out.append(("constant_term", prefix(rng) + render(with_term(i, [(c, 0)]), rng)))
            continue
        out.append(("power_exponent", prefix(rng) + render(with_term(i, [(c * n, n)]), rng)))
        if n != 1:
            out.append(("power_coefficient", prefix(rng) + render(with_term(i, [(c, n - 1)]), rng)))
        if abs(c) != 1:
            sign = 1 if c > 0 else -1
            out.append(("constant_multiple", prefix(rng) + render(with_term(i, [(sign * n, n - 1)]), rng)))
        out.append(("sign_error", prefix(rng) + render(with_term(i, [(-c * n, n - 1)]), rng)))
        if len(d_terms) >= 2:
            out.append(("dropped_term", prefix(rng) + render(with_term(i, []), rng)))
    return out


def verified(terms, steps, reference):
    """Keep only steps whose label SymPy confirms; drop anything that fits two labels."""
    kept, seen = [], {}
    for label, text in steps:
        try:
            expr = parse(text)
        except Exception:
            continue
        done = sp.expand(expr.doit())
        equal = sp.expand(done - reference) == 0
        if label == "correct" and not (equal and not expr.has(sp.Derivative)):
            continue
        if label == "incomplete" and not (equal and expr.has(sp.Derivative)):
            continue
        if label not in ("correct", "incomplete") and equal:
            continue
        key = str(done) if label not in ("correct", "incomplete") else label
        seen.setdefault(key, set()).add(label)
        kept.append((label, text, key))
    return [(label, text) for label, text, key in kept if len(seen[key]) == 1]


def random_function(rng):
    k = rng.choice([1, 2, 2, 3, 3, 3, 4])
    exponents = rng.sample(EXPONENTS, k)
    exponents = list(dict.fromkeys(exponents))
    terms = [(F(rng.choice(COEFFICIENTS)) * rng.choice([1, 1, -1]), F(n)) for n in exponents]
    if rng.random() < 0.6:
        terms.append((F(rng.randint(1, 15)) * rng.choice([1, -1]), F(0)))
    rng.shuffle(terms)
    return terms


def terms_of(expression: str):
    """Bank problems like (x^3 + 2x)/x -> [(1, 2), (2, 0)] after expanding."""
    expr = sp.expand(parse(expression))
    terms = []
    for t in sp.Add.make_args(expr):
        c, rest = t.as_coeff_Mul()
        n = sp.degree(rest, X) if rest.is_polynomial(X) else rest.as_base_exp()[1]
        if rest == 1:
            n = 0
        terms.append((F(str(c)), F(str(n))))
    return terms


def main():
    rng = random.Random(SEED)
    rows, seen_functions = [], set()

    while len(seen_functions) < N_PROBLEMS:
        terms = random_function(rng)
        problem_text = render(terms, rng)
        expr = sp.expand(parse(problem_text))
        if str(expr) in seen_functions or len(derivative_terms(terms)) == 0:
            continue
        seen_functions.add(str(expr))
        reference = sp.expand(sp.diff(expr, X))
        group = f"gen-{len(seen_functions):04d}"
        for label, step in verified(terms, steps_for(terms, rng), reference):
            rows.append([group, "generated", problem_text, str(reference), step, label])

    for p in list_problems():
        terms = terms_of(p["expression"])
        reference = sp.expand(parse(p["reference_derivative"]))
        if not derivative_terms(terms):
            steps = [("correct", "0"), ("correct", "dy/dx = 0"), ("incomplete", "d/dx(7)"),
                     ("constant_term", p["expression"])]
        else:
            steps = steps_for(terms, rng)
        for label, step in verified(terms, steps, reference):
            rows.append([f"bank-{p['id']:02d}", "bank", p["expression"], p["reference_derivative"], step, label])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["example_id", "group", "source", "problem", "reference", "step", "label"])
        for i, row in enumerate(rows, start=1):
            writer.writerow([i, *row])

    print(f"Saved {len(rows)} labelled steps to {OUT}")
    for source in ("generated", "bank"):
        counts = Counter(r[5] for r in rows if r[1] == source)
        groups = len({r[0] for r in rows if r[1] == source})
        print(f"\n{source}: {sum(counts.values())} steps from {groups} problems")
        for label in LABELS:
            print(f"  {label:<18} {counts[label]}")


if __name__ == "__main__":
    main()

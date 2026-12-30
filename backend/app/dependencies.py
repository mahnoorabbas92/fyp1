"""Step dependency links for the solution trace: which earlier steps each step builds on."""
from app.math_engine import InputError, _equivalent, _run_with_time_limit, parse


def _usable(step: dict) -> bool:
    return step["kind"] == "step" and step["outcome"] != "uncertain"


def link_step(earlier: list[dict], new_expression: str) -> tuple[list[int], str]:
    """Earlier: dicts with position, kind, outcome, expression, in the order they were checked."""
    usable = [s for s in earlier if _usable(s)]
    if not usable:
        return [], "start"
    try:
        new = parse(new_expression)
    except InputError:
        return [usable[-1]["position"]], "continues"

    same = []
    for step in usable:
        try:
            result = _run_with_time_limit(_equivalent, new, parse(step["expression"]))
        except InputError:
            continue
        if result is not None and result[0] == "equivalent":
            same.append(step["position"])
    if same:
        return same, "same_value"
    return [usable[-1]["position"]], "continues"

"""First-error detection over a solution trace, using step dependencies."""
FIRST, PROPAGATED, INDEPENDENT, FOLLOW_ON, OK = (
    "first_error", "propagated_error", "independent_error", "follow_on_error", "ok")
ERROR_ROLES = {FIRST, PROPAGATED, INDEPENDENT, FOLLOW_ON}


def step_roles(steps: list[dict]) -> list[str]:
    roles: list[str] = []
    outcome_at: dict[int, str] = {}
    seen_error = False
    for index, step in enumerate(steps):
        position = step.get("position", index + 1)
        outcome_at[position] = step["outcome"]
        if step["kind"] != "step" or step["outcome"] != "incorrect":
            roles.append(OK)
            continue
        if not seen_error:
            roles.append(FIRST)
            seen_error = True
            continue
        depends = [outcome_at.get(p) for p in step.get("depends_on") or []]
        link = step.get("link_type")
        if link == "same_value" and "incorrect" in depends:
            roles.append(PROPAGATED)
        elif link in ("continues", "start") and depends and "incorrect" not in depends:
            roles.append(INDEPENDENT)
        else:
            roles.append(FOLLOW_ON)
    return roles


def first_error_position(steps: list[dict]) -> int | None:
    for i, role in enumerate(step_roles(steps)):
        if role == FIRST:
            return steps[i].get("position", i + 1)
    return None


def plain_steps(rows) -> list[dict]:
    """Turn saved AttemptStep rows into the dicts used above."""
    return [{"position": r.position, "kind": r.kind, "outcome": r.outcome,
             "link_type": r.link_type, "depends_on": r.depends_on} for r in rows]

"""Runs the versioned benchmark (ml/benchmark/benchmark_v1.json) through the real checking code."""
import json
from collections import Counter, defaultdict
from pathlib import Path

from app.checking import check_problem_step
from app.custom_questions import custom_problem
from app.dependencies import link_step
from app.trace import first_error_position, step_roles

HERE = Path(__file__).parent
BENCHMARK = HERE / "benchmark" / "benchmark_v1.json"
REPORT = HERE / "reports" / "benchmark.md"


def run_case(case: dict) -> dict:
    problem = custom_problem(case["question"])
    saved, rows = [], []
    for position, step in enumerate(case["steps"], start=1):
        result = check_problem_step(problem, step["text"])
        depends, link = link_step(saved, result["expression"])
        saved.append({"position": position, "kind": "step", "outcome": result["outcome"],
                      "expression": result["expression"], "depends_on": depends, "link_type": link})
        rows.append(result)
    return {"results": rows, "roles": step_roles(saved), "first": first_error_position(saved),
            "model_supported": problem["model_supported"]}


def evaluate() -> dict:
    cases = json.loads(BENCHMARK.read_text(encoding="utf-8"))
    total_steps = ok_steps = 0
    first_total = first_ok = 0
    role_total = role_ok = 0
    cat_total = cat_ok = cat_uncertain = 0
    by_tag = defaultdict(lambda: [0, 0])
    misses = []
    for case in cases["cases"]:
        got = run_case(case)
        expected_first = next((i + 1 for i, r in enumerate(case["roles"]) if r == "first_error"), None)
        first_total += 1
        first_ok += got["first"] == expected_first
        if got["first"] != expected_first:
            misses.append(f"{case['id']}: first error expected at {expected_first}, got {got['first']}")
        for i, step in enumerate(case["steps"]):
            res = got["results"][i]
            hit = res["outcome"] == step["outcome"]
            total_steps += 1
            ok_steps += hit
            for tag in case["tags"]:
                by_tag[tag][0] += 1
                by_tag[tag][1] += hit
            if not hit:
                misses.append(f"{case['id']} step {i + 1} ({step['text']}): expected {step['outcome']}, got {res['outcome']}")
            role_total += 1
            role_ok += got["roles"][i] == case["roles"][i]
            if got["roles"][i] != case["roles"][i]:
                misses.append(f"{case['id']} step {i + 1}: expected role {case['roles'][i]}, got {got['roles'][i]}")
            if step.get("category") and got["model_supported"]:
                cat_total += 1
                if res["error_category"] is None:
                    cat_uncertain += 1
                cat_ok += res["error_category"] == step["category"]
    return dict(version=cases["version"], cases=len(cases["cases"]), steps=(ok_steps, total_steps),
                first=(first_ok, first_total), roles=(role_ok, role_total),
                categories=(cat_ok, cat_total, cat_uncertain), tags=dict(by_tag), misses=misses)


def pct(a, b):
    return f"{a}/{b} ({100 * a / b:.0f}%)" if b else "n/a"


def write_report(r: dict) -> str:
    tag_rows = "\n".join(f"| {t} | {pct(v[1], v[0])} |" for t, v in sorted(r["tags"].items()))
    lines = [
        f"# Mathlytic benchmark report ({r['version']})", "",
        "A small hand-written benchmark of student attempts (correct steps, equivalent answer forms, edge cases and "
        "injected errors). It tests the whole checking chain: SymPy maths check, mistake-type model, step links and "
        "first-error detection. It is a regression test, not a claim about real students: the cases were written by "
        "the team, so a high score shows the checks work on these cases only.", "",
        f"- Cases: {r['cases']}",
        f"- Step outcome accuracy: **{pct(*r['steps'])}**",
        f"- First-error identification: **{pct(*r['first'])}** of attempts",
        f"- Error relation (first / propagated / independent / follow-on) accuracy: **{pct(*r['roles'])}** of steps",
        f"- Mistake-type accuracy on basic-rules injected errors: **{pct(r['categories'][0], r['categories'][1])}**"
        f" ({r['categories'][2]} left as Uncertain because the model was not confident)", "",
        "## Step outcome accuracy by case type", "", "| Tag | Steps right |", "|---|---|", tag_rows, "",
        "## Misses", ""]
    lines += [f"- {m}" for m in r["misses"]] or ["None."]
    lines += ["", "## Limits", "",
              "- Only single-variable differentiation; mistake-type naming only for basic rules.",
              "- A restated wrong value is only recognised when it is mathematically equal to the earlier wrong step.",
              "- First-error detection never claims more than the links show: a different wrong value after a wrong step "
              "is reported as \"may follow from it or be new\"."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    result = evaluate()
    REPORT.write_text(write_report(result), encoding="utf-8")
    print(REPORT.read_text(encoding="utf-8"))

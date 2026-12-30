"""Loads the problem bank (the JSON files in app/data) once, when the server starts."""
import json
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"


def _load() -> dict[int, dict]:
    problems = {}
    for path in sorted(DATA_DIR.glob("problems_*.json")):
        for problem in json.loads(path.read_text(encoding="utf-8")):
            problems[problem["id"]] = problem
    return problems


PROBLEMS = _load()


def get_problem(problem_id: int) -> dict | None:
    return PROBLEMS.get(problem_id)


def list_problems(topic: str | None = None) -> list[dict]:
    return [p for p in PROBLEMS.values() if topic is None or p["topic"] == topic]


def topic_counts() -> dict[str, int]:
    counts: dict[str, int] = {}
    for p in PROBLEMS.values():
        counts[p["topic"]] = counts.get(p["topic"], 0) + 1
    return counts
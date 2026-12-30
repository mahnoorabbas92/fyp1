"""Saving attempts and their steps."""
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.dependencies import link_step
from app.models import Attempt, AttemptStep, Student
from app.trace import plain_steps, step_roles

MAX_ACTIVE_SECONDS = 4 * 60 * 60


def get_or_start(db: Session, student: Student, problem: dict, attempt_id: int | None) -> Attempt:
    if attempt_id is None:
        custom = problem["id"] < 0
        attempt = Attempt(student_id=student.id, problem_id=problem["id"], topic=problem["topic"],
                          question_text=problem["expression"] if custom else None)
        db.add(attempt)
        db.flush()
        return attempt

    attempt = db.get(Attempt, attempt_id)
    if attempt is None or attempt.student_id != student.id or attempt.problem_id != problem["id"]:
        raise HTTPException(status_code=404, detail="Attempt not found.")
    if attempt.status != "in_progress":
        raise HTTPException(status_code=409, detail="This attempt is finished. Open the problem again to start a new one.")
    return attempt


def update_time(attempt: Attempt, active_seconds: int) -> None:
    seconds = max(0, min(int(active_seconds), MAX_ACTIVE_SECONDS))
    attempt.active_seconds = max(attempt.active_seconds or 0, seconds)


def save_step(db: Session, attempt: Attempt, kind: str, text: str, result: dict) -> AttemptStep:
    earlier = list(db.scalars(select(AttemptStep).where(AttemptStep.attempt_id == attempt.id)
                              .order_by(AttemptStep.position)))
    depends_on, link_type = None, None
    if kind == "step":
        depends_on, link_type = link_step(
            [{"position": e.position, "kind": e.kind, "outcome": e.outcome, "expression": e.expression}
             for e in earlier], result["expression"])
    row = AttemptStep(
        attempt_id=attempt.id,
        position=len(earlier) + 1,
        kind=kind,
        input_text=text[:500],
        expression=result["expression"][:1000],
        outcome=result["outcome"],
        method=result["method"],
        error_category=result["error_category"],
        confidence=result["confidence"],
        model_version=result["model_version"],
        link_type=link_type,
        depends_on=depends_on,
    )
    db.add(row)
    db.flush()
    return row


def role_of(db: Session, attempt: Attempt, row: AttemptStep) -> str:
    """Role of a just-saved step in the attempt's trace (first_error, propagated_error, ...)."""
    rows = list(db.scalars(select(AttemptStep).where(AttemptStep.attempt_id == attempt.id)
                           .order_by(AttemptStep.position)))
    roles = step_roles(plain_steps(rows))
    return roles[[r.id for r in rows].index(row.id)]


def finish(attempt: Attempt, status: str) -> None:
    attempt.status = status
    attempt.finished_at = datetime.now(timezone.utc)


def problem_statuses(db: Session, student: Student) -> dict[int, str]:
    """{problem_id: "solved" | "attempted"} for this student; missing ids are "new"."""
    rows = db.execute(select(Attempt.problem_id, Attempt.status).where(Attempt.student_id == student.id)).all()
    statuses: dict[int, str] = {}
    for problem_id, status in rows:
        if status == "solved":
            statuses[problem_id] = "solved"
        else:
            statuses.setdefault(problem_id, "attempted")
    return statuses
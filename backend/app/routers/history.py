"""Solution history, graphs, worked examples, optional email sharing and analytics."""
from datetime import date, datetime, time, timedelta, timezone

import sympy as sp
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import classifier
from app.core.config import SHARE_DAILY_LIMIT
from app.core.mailer import send_email
from app.custom_questions import attempt_problem
from app.db import get_db
from app.deps import get_current_student
from app.examples import example_for
from app.emails import share_email
from app.graphing import graph_data, graph_png
from app.math_engine import InputError, parse
from app.models import Attempt, AttemptStep, EmailShare, Student
from app.models.student import utcnow
from app.problem_bank import get_problem
from app.schemas.history import (AnalyticsOut, AttemptDetail, AttemptSummary, ErrorStat, ExampleOut, GraphOut,
                                 ShareIn, ShareOut, StepOut, TopicStat)
from app.trace import FIRST, FOLLOW_ON, INDEPENDENT, PROPAGATED, first_error_position, plain_steps, step_roles

router = APIRouter(tags=["history"])
MIN_OBSERVATIONS = 5


def _own_attempt(db: Session, student: Student, attempt_id: int) -> Attempt:
    attempt = db.get(Attempt, attempt_id)
    if attempt is None or attempt.student_id != student.id:
        raise HTTPException(status_code=404, detail="Attempt not found.")
    return attempt


def _steps(db: Session, attempt: Attempt) -> list[AttemptStep]:
    return list(db.scalars(select(AttemptStep).where(AttemptStep.attempt_id == attempt.id).order_by(AttemptStep.position)))


def _latex(step: AttemptStep) -> str:
    try:
        return sp.latex(parse(step.expression))
    except (InputError, Exception):
        return step.input_text


def _summary(attempt: Attempt, steps: list[AttemptStep], shared: bool = False) -> dict:
    problem = attempt_problem(attempt) or {}
    plain = plain_steps(steps)
    checked = [st for st in steps if st.kind == "step"]
    return dict(id=attempt.id, problem_id=attempt.problem_id, topic=attempt.topic,
                problem_latex=problem.get("latex", ""), status=attempt.status,
                active_seconds=attempt.active_seconds or 0, started_at=attempt.started_at,
                finished_at=attempt.finished_at, step_count=len(steps),
                correct_steps=sum(st.outcome == "correct" for st in checked),
                incorrect_steps=sum(st.outcome == "incorrect" for st in checked),
                first_error_position=first_error_position(plain),
                path=[dict(kind=st.kind, outcome=st.outcome) for st in steps], shared=shared,
                question_text=attempt.question_text)


def _shared_ids(db: Session, student: Student) -> set[int]:
    return set(db.scalars(select(EmailShare.attempt_id)
                          .where(EmailShare.student_id == student.id, EmailShare.status == "sent")))


def _shares_today(db: Session, student: Student) -> int:
    since = utcnow() - timedelta(days=1)
    return db.scalar(select(func.count()).select_from(EmailShare)
                     .where(EmailShare.student_id == student.id, EmailShare.status == "sent",
                            EmailShare.created_at >= since)) or 0


def _seconds_between(start, end) -> int | None:
    if start is None or end is None:
        return None
    if (start.tzinfo is None) != (end.tzinfo is None):
        start, end = start.replace(tzinfo=None), end.replace(tzinfo=None)
    return max(0, round((end - start).total_seconds()))


STATUSES = {"solved", "not_solved", "in_progress"}


def _squash(text: str | None) -> str:
    """Lower case, no spaces, and x**3 / 4*x written the way students type them (x^3, 4x)."""
    return "".join((text or "").lower().replace("**", "^").replace("*", "").split())


def _matches(attempt: Attempt, needle: str) -> bool:
    problem = attempt_problem(attempt) or {}
    haystack = [attempt.question_text, attempt.topic, problem.get("expression"), problem.get("statement")]
    return any(needle in _squash(h) for h in haystack)


@router.get("/attempts", response_model=list[AttemptSummary])
def history(q: str | None = Query(None, max_length=100), topic: str | None = None, status: str | None = None,
            date_from: date | None = None, date_to: date | None = None,
            student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    """Newest first. Optional filters: problem text, topic, status and a date range (inclusive)."""
    query = select(Attempt).where(Attempt.student_id == student.id)
    if topic:
        query = query.where(Attempt.topic == topic)
    if status:
        if status not in STATUSES:
            raise HTTPException(status_code=422, detail="Unknown status filter.")
        query = query.where(Attempt.status == status)
    if date_from:
        query = query.where(Attempt.started_at >= datetime.combine(date_from, time.min, timezone.utc))
    if date_to:
        query = query.where(Attempt.started_at < datetime.combine(date_to + timedelta(days=1), time.min, timezone.utc))
    attempts = list(db.scalars(query.order_by(Attempt.started_at.desc())))
    needle = _squash(q)
    if needle:
        attempts = [a for a in attempts if _matches(a, needle)]
    shared = _shared_ids(db, student)
    return [_summary(a, _steps(db, a), a.id in shared) for a in attempts]


@router.get("/attempts/{attempt_id}", response_model=AttemptDetail)
def attempt_detail(attempt_id: int, student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    attempt = _own_attempt(db, student, attempt_id)
    steps = _steps(db, attempt)
    roles = step_roles(plain_steps(steps))
    out = []
    for step, role in zip(steps, roles):
        title, explanation = classifier.ERRORS.get(step.error_category, (None, None))
        out.append(StepOut(position=step.position, kind=step.kind, input_text=step.input_text, latex=_latex(step),
                           outcome=step.outcome, error_title=title, explanation=explanation,
                           confidence=step.confidence, role=role,
                           depends_on=step.depends_on or [], link_type=step.link_type,
                           seconds_from_start=_seconds_between(attempt.started_at, step.created_at)))
    problem = attempt_problem(attempt) or {}
    answer = problem.get("reference_latex") if attempt.status != "in_progress" else None
    return AttemptDetail(**_summary(attempt, steps, attempt.id in _shared_ids(db, student)), steps=out,
                         correct_answer_latex=answer)


@router.get("/attempts/{attempt_id}/graph", response_model=GraphOut)
def attempt_graph(attempt_id: int, student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    """Graphs appear only after the question is finished, so they cannot be used to peek at the answer."""
    attempt = _own_attempt(db, student, attempt_id)
    if attempt.status == "in_progress":
        raise HTTPException(status_code=409, detail="Finish the question first to see its graphs.")
    return graph_data(attempt_problem(attempt))


@router.get("/problems/{problem_id}/example", response_model=ExampleOut)
def worked_example(problem_id: int, student: Student = Depends(get_current_student)):
    """A worked example from a different problem of the same topic (never this problem's own answer)."""
    problem = get_problem(problem_id)
    if problem is None:
        raise HTTPException(status_code=404, detail="Problem not found.")
    example = example_for(problem)
    if example is None:
        raise HTTPException(status_code=404, detail="No worked example is available for this topic yet.")
    return example


@router.post("/attempts/{attempt_id}/share", response_model=ShareOut)
def share_attempt(attempt_id: int, data: ShareIn, student: Student = Depends(get_current_student),
                  db: Session = Depends(get_db)):
    """Optional email to a teacher."""
    attempt = _own_attempt(db, student, attempt_id)
    if _shares_today(db, student) >= SHARE_DAILY_LIMIT:
        raise HTTPException(status_code=429, detail=f"You can share up to {SHARE_DAILY_LIMIT} attempts a day. "
                                                    "Please try again tomorrow.")
    problem = attempt_problem(attempt)
    steps = _steps(db, attempt)
    roles = step_roles(plain_steps(steps))
    rows = [dict(label="Final answer" if st.kind == "final_answer" else f"Step {st.position}",
                 input_text=st.input_text, outcome=st.outcome, role=role,
                 mistake=classifier.ERRORS.get(st.error_category, (None,))[0])
            for st, role in zip(steps, roles)]
    finished = attempt.status != "in_progress"
    text, html = share_email(student.full_name, data.note, attempt.topic, problem["expression"], attempt.status,
                             attempt.active_seconds or 0, rows, has_graph=finished)
    inline, attachments = {}, []
    if finished:
        png = graph_png(graph_data(problem), f"y = {problem['expression']} and its derivative")
        inline["graph"] = ("image/png", png)
        attachments.append(("mathlytic-graph.png", "image/png", png))
    sent = send_email(data.teacher_email, f"Mathlytic attempt shared by {student.full_name}", text, html=html,
                      reply_to=student.email, attachments=attachments, inline_images=inline)
    db.add(EmailShare(student_id=student.id, attempt_id=attempt.id, recipient=str(data.teacher_email),
                      status="sent" if sent else "failed"))
    db.commit()
    if not sent:
        raise HTTPException(status_code=502, detail="The email could not be sent right now. Please try again later.")
    return ShareOut(message=f"Your attempt was sent to {data.teacher_email}.")


@router.get("/analytics/summary", response_model=AnalyticsOut)
def analytics(student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    """Descriptive numbers only, always with their denominators."""
    mine = Attempt.student_id == student.id
    attempts = list(db.scalars(select(Attempt).where(mine)))
    ids = [a.id for a in attempts]
    topics: dict[str, TopicStat] = {}
    for a in attempts:
        t = topics.setdefault(a.topic, TopicStat(topic=a.topic, attempted=0, solved=0))
        t.attempted += 1
        t.solved += a.status == "solved"

    steps_checked = counted = carried = unclear = 0
    errors: dict[str, int] = {}
    if ids:
        rows = db.scalars(select(AttemptStep).where(AttemptStep.attempt_id.in_(ids))
                          .order_by(AttemptStep.attempt_id, AttemptStep.position)).all()
        by_attempt: dict[int, list[AttemptStep]] = {}
        for row in rows:
            by_attempt.setdefault(row.attempt_id, []).append(row)
        for steps in by_attempt.values():
            for st, role in zip(steps, step_roles(plain_steps(steps))):
                if st.kind != "step":
                    continue
                steps_checked += 1
                if role in (FIRST, INDEPENDENT):
                    counted += 1
                    if st.error_category:
                        errors[st.error_category] = errors.get(st.error_category, 0) + 1
                elif role == PROPAGATED:
                    carried += 1
                elif role == FOLLOW_ON:
                    unclear += 1
    solved_times = [a.active_seconds or 0 for a in attempts if a.status == "solved"]
    return AnalyticsOut(
        attempts_counted=len(attempts), steps_checked=steps_checked, mistakes_counted=counted,
        carried_forward_steps=carried, unclear_steps=unclear,
        insufficient_evidence=len(attempts) < MIN_OBSERVATIONS,
        avg_seconds_solved=round(sum(solved_times) / len(solved_times)) if solved_times else None,
        by_topic=sorted(topics.values(), key=lambda t: t.topic),
        common_errors=[ErrorStat(category=c, title=classifier.ERRORS.get(c, (c,))[0], count=n)
                       for c, n in sorted(errors.items(), key=lambda kv: -kv[1])[:5]],
    )

"""Topics, problems, step checking and attempts."""
import sympy as sp
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import attempts, classifier
from app.checking import check_problem_answer, check_problem_step
from app.custom_questions import attempt_problem, custom_problem
from app.db import get_db
from app.examples import example_for_expression
from app.deps import get_current_student
from app.math_engine import InputError, parse
from app.models import Attempt, Student
from app.problem_bank import get_problem, list_problems, topic_counts
from app.schemas.problems import (AnswerIn, CheckOut, GiveUpIn, GiveUpOut, ModelInfoOut, PreviewIn, PreviewOut,
                                  ProblemOut, QuestionIn, QuestionOut, StepIn, TopicOut)

router = APIRouter(tags=["problems"])


def find_problem(problem_id: int) -> dict:
    problem = get_problem(problem_id)
    if problem is None:
        raise HTTPException(status_code=404, detail="Problem not found.")
    return problem


def resolve_problem(problem_id: int, question: str | None) -> dict:
    """Problem id 0 means "the question the student wrote", sent along with each request."""
    if problem_id == 0:
        try:
            return custom_problem(question or "")
        except InputError as err:
            raise HTTPException(status_code=400, detail=str(err))
    return find_problem(problem_id)


@router.post("/questions/preview", response_model=QuestionOut)
def question_preview(data: QuestionIn, student: Student = Depends(get_current_student)):
    """The student writes a question: Mathlytic reads it and returns a relevant worked example."""
    try:
        problem = custom_problem(data.question)
    except InputError as err:
        raise HTTPException(status_code=400, detail=str(err))
    example = example_for_expression(parse(problem["expression"]))
    return {**problem, "id": 0, "example": example}


@router.get("/topics", response_model=list[TopicOut])
def topics(student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    statuses = attempts.problem_statuses(db, student)
    out = []
    for name, count in topic_counts().items():
        solved = sum(1 for p in list_problems(name) if statuses.get(p["id"]) == "solved")
        out.append(TopicOut(name=name, problem_count=count, solved_count=solved))
    return out


@router.get("/problems", response_model=list[ProblemOut])
def problems(topic: str | None = None, student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    statuses = attempts.problem_statuses(db, student)
    return [{**p, "status": statuses.get(p["id"], "new")} for p in list_problems(topic)]


@router.get("/problems/{problem_id}", response_model=ProblemOut)
def problem(problem_id: int, student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    p = find_problem(problem_id)
    return {**p, "status": attempts.problem_statuses(db, student).get(problem_id, "new")}


@router.post("/problems/{problem_id}/check-step", response_model=CheckOut)
def check_step(problem_id: int, data: StepIn, student: Student = Depends(get_current_student),
               db: Session = Depends(get_db)):
    problem = resolve_problem(problem_id, data.question)
    try:
        result = check_problem_step(problem, data.step)
    except InputError as err:
        raise HTTPException(status_code=400, detail=str(err))

    attempt = attempts.get_or_start(db, student, problem, data.attempt_id)
    row = attempts.save_step(db, attempt, "step", data.step, result)
    role = attempts.role_of(db, attempt, row)
    attempts.update_time(attempt, data.active_seconds)
    db.commit()
    is_wrong = result["outcome"] == "incorrect"
    return {**result, "attempt_id": attempt.id, "attempt_status": attempt.status,
            "first_error": role == "first_error",
            "after_earlier_error": is_wrong and role != "first_error",
            "error_relation": role if is_wrong else None}


@router.post("/problems/{problem_id}/check-answer", response_model=CheckOut)
def check_answer(problem_id: int, data: AnswerIn, student: Student = Depends(get_current_student),
                 db: Session = Depends(get_db)):
    problem = resolve_problem(problem_id, data.question)
    try:
        result = check_problem_answer(problem, data.answer)
    except InputError as err:
        raise HTTPException(status_code=400, detail=str(err))

    attempt = attempts.get_or_start(db, student, problem, data.attempt_id)
    attempts.save_step(db, attempt, "final_answer", data.answer, result)
    attempts.update_time(attempt, data.active_seconds)
    answer_latex = None
    if result["outcome"] == "correct":
        attempts.finish(attempt, "solved")
        answer_latex = problem["reference_latex"]
    db.commit()
    return {**result, "attempt_id": attempt.id, "attempt_status": attempt.status,
            "correct_answer_latex": answer_latex}


@router.post("/attempts/{attempt_id}/give-up", response_model=GiveUpOut)
def give_up(attempt_id: int, data: GiveUpIn, student: Student = Depends(get_current_student),
            db: Session = Depends(get_db)):
    attempt = db.get(Attempt, attempt_id)
    if attempt is None or attempt.student_id != student.id:
        raise HTTPException(status_code=404, detail="Attempt not found.")
    if attempt.status == "in_progress":
        attempts.update_time(attempt, data.active_seconds)
        attempts.finish(attempt, "not_solved")
        db.commit()
    return GiveUpOut(attempt_status=attempt.status, correct_answer_latex=attempt_problem(attempt)["reference_latex"])


@router.post("/math/preview", response_model=PreviewOut)
def preview(data: PreviewIn, student: Student = Depends(get_current_student)):
    """Live preview while typing: how Mathlytic reads the step, as LaTeX."""
    try:
        return PreviewOut(latex=sp.latex(parse(data.text)))
    except InputError as err:
        raise HTTPException(status_code=400, detail=str(err))


@router.get("/model/info", response_model=ModelInfoOut)
def model_info(student: Student = Depends(get_current_student)):
    """Which trained model is loaded (for the demo and the evaluation report)."""
    info = classifier.model_info()
    if info is None:
        raise HTTPException(status_code=503, detail="The step classifier is not loaded. Run: python -m ml.train")
    return info
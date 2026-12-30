"""Student Dashboard: progress numbers from the student's own attempts only."""
from fastapi import APIRouter, Depends
from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_student
from app.models import Attempt, Student
from app.schemas.dashboard import DashboardSummary, SuccessRate

router = APIRouter(tags=["dashboard"])

MIN_OBSERVATIONS = 5


@router.get("/dashboard/summary", response_model=DashboardSummary)
def summary(student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    mine = Attempt.student_id == student.id

    attempted = db.scalar(select(func.count(distinct(Attempt.problem_id))).where(mine))
    solved = db.scalar(select(func.count(distinct(Attempt.problem_id))).where(mine, Attempt.status == "solved"))
    seconds = db.scalar(select(func.coalesce(func.sum(Attempt.active_seconds), 0)).where(mine))

    insufficient = attempted < MIN_OBSERVATIONS
    percent = None if insufficient else round(100 * solved / attempted)

    return DashboardSummary(
        has_data=attempted > 0,
        problems_attempted=attempted,
        problems_solved=solved,
        success_rate=SuccessRate(solved=solved, attempted=attempted, percent=percent, insufficient_evidence=insufficient),
        practice_seconds=seconds,
    )
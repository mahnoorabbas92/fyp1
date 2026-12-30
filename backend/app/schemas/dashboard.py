from pydantic import BaseModel


class SuccessRate(BaseModel):
    solved: int
    attempted: int
    percent: int | None
    insufficient_evidence: bool


class DashboardSummary(BaseModel):
    has_data: bool
    problems_attempted: int
    problems_solved: int
    success_rate: SuccessRate
    practice_seconds: int
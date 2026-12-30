from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class StepOut(BaseModel):
    position: int
    kind: str
    input_text: str
    latex: str
    outcome: str
    error_title: str | None = None
    explanation: str | None = None
    confidence: float | None = None
    role: str = "ok"
    depends_on: list[int] = []
    link_type: str | None = None
    seconds_from_start: int | None = None


class PathPoint(BaseModel):
    kind: str
    outcome: str


class AttemptSummary(BaseModel):
    id: int
    problem_id: int
    topic: str
    problem_latex: str
    status: str
    active_seconds: int
    started_at: datetime
    finished_at: datetime | None = None
    step_count: int
    correct_steps: int = 0
    incorrect_steps: int = 0
    first_error_position: int | None = None
    path: list[PathPoint] = []
    shared: bool = False
    question_text: str | None = None


class AttemptDetail(AttemptSummary):
    steps: list[StepOut]
    correct_answer_latex: str | None = None


class GraphOut(BaseModel):
    x: list[float]
    f: list[float | None]
    df: list[float | None]
    f_latex: str
    df_latex: str
    x_min: float
    x_max: float
    y_limit: float


class TraceStep(BaseModel):
    latex: str
    note: str


class ExampleOut(BaseModel):
    problem_latex: str
    difficulty: str
    rules: list[str] = []
    trace: list[TraceStep]


class ShareIn(BaseModel):
    teacher_email: EmailStr
    note: str | None = Field(default=None, max_length=500)


class ShareOut(BaseModel):
    message: str


class TopicStat(BaseModel):
    topic: str
    attempted: int
    solved: int


class ErrorStat(BaseModel):
    category: str
    title: str
    count: int


class AnalyticsOut(BaseModel):
    attempts_counted: int
    steps_checked: int
    mistakes_counted: int
    carried_forward_steps: int = 0
    unclear_steps: int = 0
    insufficient_evidence: bool
    avg_seconds_solved: int | None = None
    by_topic: list[TopicStat]
    common_errors: list[ErrorStat]

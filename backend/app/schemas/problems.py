from pydantic import BaseModel

from app.schemas.history import ExampleOut


class TopicOut(BaseModel):
    name: str
    problem_count: int
    solved_count: int = 0


class ProblemOut(BaseModel):
    """What a student may see."""
    id: int
    topic: str
    statement: str
    latex: str
    difficulty: str
    estimated_minutes: int
    rules: list[str]
    status: str = "new"


class StepIn(BaseModel):
    step: str
    question: str | None = None
    attempt_id: int | None = None
    active_seconds: int = 0


class AnswerIn(BaseModel):
    answer: str
    question: str | None = None
    attempt_id: int | None = None
    active_seconds: int = 0


class GiveUpIn(BaseModel):
    active_seconds: int = 0


class GiveUpOut(BaseModel):
    attempt_status: str
    correct_answer_latex: str


class PreviewIn(BaseModel):
    text: str


class PreviewOut(BaseModel):
    latex: str


class CheckOut(BaseModel):
    outcome: str
    message: str
    method: str
    checked_by: str
    expression: str
    latex: str
    error_category: str | None = None
    error_title: str | None = None
    explanation: str | None = None
    confidence: float | None = None
    model_version: str | None = None
    attempt_id: int | None = None
    attempt_status: str | None = None
    correct_answer_latex: str | None = None
    first_error: bool = False
    after_earlier_error: bool = False
    error_relation: str | None = None


class ModelInfoOut(BaseModel):
    version: str
    trained_at: str
    model_name: str
    threshold: float
    test_macro_f1: float


class QuestionIn(BaseModel):
    question: str


class QuestionOut(BaseModel):
    """A question the student wrote, as Mathlytic understood it, with a relevant worked example."""
    id: int
    topic: str
    statement: str
    latex: str
    difficulty: str
    estimated_minutes: int
    rules: list[str]
    model_supported: bool
    example: ExampleOut | None = None

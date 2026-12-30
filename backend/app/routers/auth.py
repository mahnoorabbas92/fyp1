from datetime import datetime, timedelta, timezone

from email_validator import EmailNotValidError, validate_email
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_token, hash_password, verify_password
from app.core.validation import check_new_password, clean_name
from app.db import get_db
from app.deps import get_current_student
from app.models import Student
from app.schemas.auth import AuthOut, LoginIn, SignUpIn, StudentOut

router = APIRouter(tags=["auth"])

MAX_FAILED_LOGINS = 5
LOCK_MINUTES = 15


def auth_response(student: Student) -> AuthOut:
    token = create_token(student.id, student.token_version)
    return AuthOut(access_token=token, student=StudentOut.model_validate(student, from_attributes=True))


@router.post("/auth/signup", response_model=AuthOut, status_code=201)
def signup(data: SignUpIn, db: Session = Depends(get_db)):
    full_name = clean_name(data.full_name)

    try:
        email = validate_email(data.email, check_deliverability=False).normalized.lower()
    except EmailNotValidError:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    check_new_password(data.password, data.confirm_password)
    if not data.privacy_accepted:
        raise HTTPException(status_code=400, detail="Please accept the privacy notice to continue.")

    if db.scalar(select(Student).where(Student.email == email)):
        raise HTTPException(status_code=409, detail="This email is already registered. Please log in or use a different email.")

    now = datetime.now(timezone.utc)
    student = Student(
        full_name=full_name,
        email=email,
        password_hash=hash_password(data.password),
        consent_given=data.research_consent,
        consent_at=now if data.research_consent else None,
        last_login_at=now,
    )
    db.add(student)
    db.commit()
    db.refresh(student)
    return auth_response(student)


@router.post("/auth/login", response_model=AuthOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    email = data.email.strip().lower()
    student = db.scalar(select(Student).where(Student.email == email))
    now = datetime.now(timezone.utc)

    if student and student.locked_until:
        locked_until = student.locked_until
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until > now:
            raise HTTPException(status_code=429, detail="Too many failed attempts. Please try again in 15 minutes.")
        student.failed_logins = 0
        student.locked_until = None

    if student is None or not verify_password(data.password, student.password_hash):
        if student:
            student.failed_logins += 1
            if student.failed_logins >= MAX_FAILED_LOGINS:
                student.locked_until = now + timedelta(minutes=LOCK_MINUTES)
            db.commit()
        raise HTTPException(status_code=401, detail="Incorrect email or password.")

    student.failed_logins = 0
    student.locked_until = None
    student.last_login_at = now
    db.commit()
    return auth_response(student)


@router.post("/auth/logout")
def logout(student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    """Bumping token_version makes every token issued before now invalid."""
    student.token_version += 1
    db.commit()
    return {"message": "You have been logged out."}


@router.get("/me", response_model=StudentOut)
def me(student: Student = Depends(get_current_student)):
    return student

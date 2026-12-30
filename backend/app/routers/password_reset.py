"""Forgot / reset password."""
import hmac

import jwt
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import FRONTEND_ORIGIN
from app.core.mailer import send_email
from app.emails import reset_email
from app.core.security import RESET_MINUTES, create_reset_token, hash_password, password_fingerprint, read_token
from app.core.validation import check_new_password
from app.db import get_db
from app.models import Student
from app.schemas.password_reset import ForgotPasswordIn, ResetPasswordIn

router = APIRouter(tags=["password reset"])

NEUTRAL = "If this email is registered, a reset link has been sent."
BAD_LINK = "This reset link is invalid or has expired. Please request a new one."


@router.post("/auth/forgot-password")
def forgot_password(data: ForgotPasswordIn, background: BackgroundTasks, db: Session = Depends(get_db)):
    email = data.email.strip().lower()
    student = db.scalar(select(Student).where(Student.email == email))
    if student is not None:
        token = create_reset_token(student.id, student.password_hash)
        link = f"{FRONTEND_ORIGIN}/reset-password?token={token}"
        text, html = reset_email(student.full_name, link, RESET_MINUTES)
        background.add_task(send_email, student.email, "Reset your Mathlytic password", text, html=html)
    return {"message": NEUTRAL}


@router.post("/auth/reset-password")
def reset_password(data: ResetPasswordIn, db: Session = Depends(get_db)):
    try:
        payload = read_token(data.token)
    except jwt.PyJWTError:
        raise HTTPException(status_code=400, detail=BAD_LINK)
    if payload.get("purpose") != "reset":
        raise HTTPException(status_code=400, detail=BAD_LINK)

    student = db.get(Student, int(payload["sub"]))
    if student is None or not hmac.compare_digest(payload.get("ph", ""), password_fingerprint(student.password_hash)):
        raise HTTPException(status_code=400, detail=BAD_LINK)

    check_new_password(data.new_password, data.confirm_password)
    student.password_hash = hash_password(data.new_password)
    student.token_version += 1
    db.commit()
    return {"message": "Your password has been reset. Please log in."}
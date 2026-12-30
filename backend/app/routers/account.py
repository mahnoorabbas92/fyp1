"""Account Settings: update name and consent, change password, delete account."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.core.validation import check_new_password, clean_name
from app.db import get_db
from app.deps import get_current_student
from app.models import Attempt, AttemptStep, EmailShare, Student
from app.routers.auth import auth_response
from app.schemas.account import ChangePasswordIn, DeleteAccountIn, UpdateMeIn
from app.schemas.auth import AuthOut, StudentOut

router = APIRouter(tags=["account"])


@router.patch("/me", response_model=StudentOut)
def update_me(data: UpdateMeIn, student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    """Update the name and/or the research-consent setting."""
    if data.full_name is not None:
        student.full_name = clean_name(data.full_name)

    if data.research_consent is not None and data.research_consent != student.consent_given:
        student.consent_given = data.research_consent
        student.consent_at = datetime.now(timezone.utc) if data.research_consent else None

    db.commit()
    return student


@router.post("/me/change-password", response_model=AuthOut)
def change_password(data: ChangePasswordIn, student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    """Needs the current password."""
    if not verify_password(data.current_password, student.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    check_new_password(data.new_password, data.confirm_password)

    student.password_hash = hash_password(data.new_password)
    student.token_version += 1
    db.commit()
    return auth_response(student)


@router.post("/me/delete", status_code=204)
def delete_account(data: DeleteAccountIn, student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    """Needs the current password and the word DELETE. Removes the student and all their records."""
    if not verify_password(data.password, student.password_hash):
        raise HTTPException(status_code=400, detail="Password is incorrect.")
    if data.confirm.strip().upper() != "DELETE":
        raise HTTPException(status_code=400, detail='Type DELETE to confirm.')

    attempt_ids = [a for (a,) in db.query(Attempt.id).filter(Attempt.student_id == student.id)]
    db.query(EmailShare).filter(EmailShare.student_id == student.id).delete(synchronize_session=False)
    if attempt_ids:
        db.query(AttemptStep).filter(AttemptStep.attempt_id.in_(attempt_ids)).delete(synchronize_session=False)
    db.query(Attempt).filter(Attempt.student_id == student.id).delete(synchronize_session=False)
    db.delete(student)
    db.commit()

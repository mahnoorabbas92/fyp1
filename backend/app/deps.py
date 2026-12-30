import time

import jwt
from fastapi import Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import RENEW_AFTER_SECONDS, create_token, read_token
from app.db import get_db
from app.models import Student

bearer = HTTPBearer(auto_error=False)


def get_current_student(
    response: Response,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> Student:
    """Each request after the first minute returns a fresh token, so only 30 minutes of inactivity end a session."""
    if credentials is None:
        raise HTTPException(status_code=401, detail="Please log in to continue.")
    try:
        payload = read_token(credentials.credentials)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Your session has expired. Please log in again.")

    student = db.get(Student, int(payload["sub"]))
    if student is None or payload.get("tv") != student.token_version:
        raise HTTPException(status_code=401, detail="Your session has expired. Please log in again.")
    if time.time() - payload.get("iat", 0) >= RENEW_AFTER_SECONDS:
        response.headers["X-Session-Token"] = create_token(student.id, student.token_version)
    return student

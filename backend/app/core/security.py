import hashlib
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import JWT_SECRET

TOKEN_MINUTES = 30
RENEW_AFTER_SECONDS = 60
RESET_MINUTES = 30


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def create_token(student_id: int, token_version: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": str(student_id), "tv": token_version, "iat": now, "exp": now + timedelta(minutes=TOKEN_MINUTES)}
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def read_token(token: str) -> dict:
    return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])


def password_fingerprint(password_hash: str) -> str:
    """Changes whenever the password changes, so a reset link stops working once it has been used."""
    return hashlib.sha256(password_hash.encode()).hexdigest()[:16]


def create_reset_token(student_id: int, password_hash: str) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=RESET_MINUTES)
    payload = {"sub": str(student_id), "purpose": "reset", "ph": password_fingerprint(password_hash), "exp": expires}
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")
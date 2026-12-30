"""Checks shared by sign up and account settings, so the rules live in one place."""
from fastapi import HTTPException


def clean_name(full_name: str) -> str:
    name = full_name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Name cannot be empty.")
    if len(name) > 100:
        raise HTTPException(status_code=400, detail="Name must be 100 characters or fewer.")
    return name


def check_new_password(password: str, confirm_password: str) -> None:
    has_letter = any(c.isalpha() for c in password)
    has_number = any(c.isdigit() for c in password)
    if len(password) < 8 or not has_letter or not has_number:
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 8 characters long and contain both letters and numbers.",
        )
    if password != confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")
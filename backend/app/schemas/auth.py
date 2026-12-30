from pydantic import BaseModel


class SignUpIn(BaseModel):
    full_name: str
    email: str
    password: str
    confirm_password: str
    privacy_accepted: bool
    research_consent: bool = False


class LoginIn(BaseModel):
    email: str
    password: str


class StudentOut(BaseModel):
    id: int
    full_name: str
    email: str
    consent_given: bool


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    student: StudentOut
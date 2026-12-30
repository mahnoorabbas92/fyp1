from pydantic import BaseModel


class UpdateMeIn(BaseModel):
    """Both fields are optional: send only what changed."""
    full_name: str | None = None
    research_consent: bool | None = None


class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str
    confirm_password: str


class DeleteAccountIn(BaseModel):
    password: str
    confirm: str

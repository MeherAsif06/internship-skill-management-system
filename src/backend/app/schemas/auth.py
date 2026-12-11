"""Authentication schemas for student registration and login."""

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.student import StudentSummary


class StudentRegisterRequest(BaseModel):
    """Payload for registering a new student account."""

    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    university: str | None = Field(default=None, max_length=180)
    major: str | None = Field(default=None, max_length=120)
    graduation_year: int | None = Field(default=None, ge=2020, le=2035)

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Password cannot be blank.")
        return value


class StudentLoginRequest(BaseModel):
    """Payload for logging in with email and password."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class AuthResponse(BaseModel):
    """Authenticated session token and student profile summary."""

    access_token: str
    token_type: str = "bearer"
    student: StudentSummary

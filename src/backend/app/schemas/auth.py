"""Authentication schemas for student registration and login."""

import re

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, Field, field_validator

from app.schemas.student import StudentSummary

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
MAX_BCRYPT_BYTES = 72

GMAIL_DOMAIN = "gmail.com"
GMAIL_ONLY_ERROR = "Only valid @gmail.com email addresses are allowed."

EMAIL_STRUCTURE_RE = re.compile(
    r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$"
)


def _clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.split())
    return cleaned or None


def _validate_email_address(value: str, *, require_gmail: bool) -> str:
    if not isinstance(value, str):
        raise ValueError(
            GMAIL_ONLY_ERROR if require_gmail else "Please enter a valid email address."
        )

    cleaned = value.strip().lower()
    if not cleaned:
        raise ValueError("Email address is required.")

    invalid_message = (
        GMAIL_ONLY_ERROR if require_gmail else "Please enter a valid email address."
    )

    if " " in cleaned or ".." in cleaned:
        raise ValueError(invalid_message)

    if not EMAIL_STRUCTURE_RE.match(cleaned):
        raise ValueError(invalid_message)

    local_part, domain = cleaned.rsplit("@", 1)
    if (
        not local_part
        or not domain
        or local_part.startswith(".")
        or local_part.endswith(".")
        or domain.startswith(".")
        or domain.endswith(".")
        or domain.startswith("-")
        or domain.endswith("-")
    ):
        raise ValueError(invalid_message)

    if require_gmail and domain != GMAIL_DOMAIN:
        raise ValueError(GMAIL_ONLY_ERROR)

    try:
        validated = validate_email(cleaned, check_deliverability=False)
        normalized = validated.normalized.strip().lower()
    except EmailNotValidError:
        raise ValueError(invalid_message)

    if require_gmail and (
        not normalized.endswith(f"@{GMAIL_DOMAIN}") or normalized.count("@") != 1
    ):
        raise ValueError(GMAIL_ONLY_ERROR)

    return normalized


class StudentRegisterRequest(BaseModel):
    """Payload for registering a new student account."""

    full_name: str = Field(..., max_length=120)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=MAX_PASSWORD_LENGTH)
    university: str | None = Field(default=None, max_length=180)
    major: str | None = Field(default=None, max_length=120)
    graduation_year: int | None = Field(default=None, ge=2020, le=2035)

    @field_validator("full_name", mode="before")
    @classmethod
    def clean_full_name(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("Full name is required.")
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Full name is required.")
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return cleaned

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _validate_email_address(value, require_gmail=True)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Password is required.")
        if len(value) < MIN_PASSWORD_LENGTH:
            raise ValueError(
                f"Password must be at least {MIN_PASSWORD_LENGTH} characters long."
            )
        if len(value.encode("utf-8")) > MAX_BCRYPT_BYTES:
            raise ValueError(
                f"Password must not exceed {MAX_BCRYPT_BYTES} bytes."
            )
        if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
            raise ValueError(
                "Password must include at least one letter and one number."
            )
        return value

    @field_validator("university", "major", mode="before")
    @classmethod
    def clean_optional_fields(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)


class StudentLoginRequest(BaseModel):
    """Payload for logging in with email and password."""

    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=MAX_PASSWORD_LENGTH)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        # Do not restrict login to @gmail.com here so existing admin accounts
        # (such as admin@example.com) can authenticate; student Gmail-only
        # enforcement is applied after credential verification in auth router.
        return _validate_email_address(value, require_gmail=False)

    @field_validator("password")
    @classmethod
    def validate_password_present(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Password is required.")
        return value


class AuthResponse(BaseModel):
    """Authenticated session token and student profile summary."""

    access_token: str
    token_type: str = "bearer"
    student: StudentSummary

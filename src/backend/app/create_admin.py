"""Create (or promote) an administrator account from the command line.

Usage (from src/backend, with the virtual environment active):

    python -m app.create_admin --email admin@example.com --name "Admin Name"

The password is typed in a hidden prompt, so it never appears in the shell history
or in the source code. If the email already belongs to a registered account, that
account is promoted to admin instead of creating a new one.
"""

import argparse
import getpass
import sys

from sqlalchemy import func, select

from app.database import SessionLocal, check_database_connection, init_db
from app.models.student import Student
from app.security import hash_password

MIN_PASSWORD_LENGTH = 8


def _read_new_password() -> str:
    password = getpass.getpass("Admin password: ")
    if len(password) < MIN_PASSWORD_LENGTH or not password.strip():
        raise SystemExit(
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters long."
        )
    if getpass.getpass("Repeat password: ") != password:
        raise SystemExit("Passwords do not match.")
    return password


def create_or_promote_admin(email: str, full_name: str | None, password: str | None) -> str:
    """Create a new admin or promote an existing account. Returns a status message."""
    normalized_email = email.strip().lower()
    with SessionLocal() as db:
        existing = db.scalar(
            select(Student).where(func.lower(Student.email) == normalized_email)
        )
        if existing:
            existing.role = "admin"
            existing.is_active = True
            if password:
                existing.password_hash = hash_password(password)
            db.commit()
            return f"Existing account {normalized_email} is now an administrator."

        if not full_name or not password:
            raise SystemExit("A name and password are required to create a new admin.")
        db.add(
            Student(
                full_name=" ".join(full_name.split()),
                email=normalized_email,
                password_hash=hash_password(password),
                role="admin",
                is_active=True,
            )
        )
        db.commit()
        return f"Administrator account {normalized_email} created."


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or promote an admin account.")
    parser.add_argument("--email", required=True, help="Admin email address")
    parser.add_argument("--name", help="Full name (required for a new account)")
    parser.add_argument(
        "--reset-password",
        action="store_true",
        help="Also set a new password when promoting an existing account",
    )
    args = parser.parse_args()

    ok, message = check_database_connection()
    if not ok:
        print(f"Cannot reach the database: {message}", file=sys.stderr)
        raise SystemExit(1)
    init_db()

    with SessionLocal() as db:
        exists = db.scalar(
            select(Student.id).where(func.lower(Student.email) == args.email.strip().lower())
        )

    password = _read_new_password() if (not exists or args.reset_password) else None
    print(create_or_promote_admin(args.email, args.name, password))


if __name__ == "__main__":
    main()

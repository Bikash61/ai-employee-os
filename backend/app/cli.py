"""First-time setup and account recovery.

    python -m app.cli setup            create the organisation and the founder's sign-in
    python -m app.cli reset-password   set a new password for an existing person
    python -m app.cli has-founder      succeeds if a founder sign-in exists
"""
import getpass
import os
import sys

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import delete, select

from .audit import record
from .db import SessionLocal
from .models import Employee, User, UserSession
from .security import hasher
from .seed import seed


def ask_password() -> str:
    # FOUNDER_PASSWORD allows unattended setup; otherwise it is typed and never shown.
    if preset := os.environ.get("FOUNDER_PASSWORD"):
        return preset if len(preset) >= 12 else sys.exit("Use at least 12 characters.")
    while True:
        password = getpass.getpass("Choose a password (12 or more characters, hidden as you type): ")
        if len(password) < 12:
            print("Use at least 12 characters.")
        elif password != getpass.getpass("Type it again: "):
            print("Those passwords don't match.")
        else:
            return password


def ask_email() -> str:
    try:
        raw = os.environ.get("FOUNDER_EMAIL") or input("Your email, for signing in: ")
        return validate_email(raw, check_deliverability=False).normalized.lower()
    except EmailNotValidError as exc:
        sys.exit(str(exc))


def setup() -> None:
    with SessionLocal() as db:
        if db.scalar(select(User.id).where(User.role == "founder").limit(1)):
            sys.exit("A founder already exists. Use reset-password if you are locked out.")
        email = ask_email()
        name = os.environ.get("FOUNDER_NAME") or input("Your name: ").strip() or "Founder"
        user = User(email=email, name=name, role="founder", password_hash=hasher.hash(ask_password()))
        db.add(user)
        made = seed(db, name)
        db.flush()
        record(db, None, "user.created", user, email=email, role="founder")
        db.commit()
        agents = len(db.scalars(select(Employee.id).where(Employee.kind == "ai_agent")).all())
    print(f"{'Created' if made else 'Found'} an organisation with {agents} AI employees. Sign in as {email}.")


def reset_password() -> None:
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == ask_email()))
        if not user:
            sys.exit("Nobody signs in with that email.")
        user.password_hash = hasher.hash(ask_password())
        db.execute(delete(UserSession).where(UserSession.user_id == user.id))
        record(db, None, "user.password_reset", user, email=user.email)
        db.commit()
    print("Password changed. Existing sessions were signed out.")


def has_founder() -> None:
    with SessionLocal() as db:
        sys.exit(0 if db.scalar(select(User.id).where(User.role == "founder").limit(1)) else 1)


if __name__ == "__main__":
    commands = {"setup": setup, "reset-password": reset_password, "has-founder": has_founder}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()

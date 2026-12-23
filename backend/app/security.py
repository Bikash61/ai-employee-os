"""Sign-in, sessions and what each person may see."""
import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Depends, HTTPException, Request
from sqlalchemy import delete, false, func, or_, select, true
from sqlalchemy.orm import Session

from .config import get_settings
from .db import get_db
from .models import Employee, LoginAttempt, Task, User, UserClientAccess, UserSession

COOKIE = "agency_session"
MAX_FAILURES = 5
LOCK_MINUTES = 15
hasher = PasswordHasher()
_DUMMY = hasher.hash(secrets.token_hex(8))


def now() -> datetime:
    return datetime.now(timezone.utc)


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def sign_in(db: Session, email: str, password: str) -> tuple[User, str]:
    email = email.strip().lower()
    since = now() - timedelta(minutes=LOCK_MINUTES)
    failures = db.scalar(select(func.count()).select_from(LoginAttempt).where(
        LoginAttempt.email == email, LoginAttempt.created_at > since))
    if failures >= MAX_FAILURES:
        raise HTTPException(429, f"Too many failed sign-ins. Try again in {LOCK_MINUTES} minutes.")
    user = db.scalar(select(User).where(User.email == email))
    try:
        # Always do the hash work, so timing does not reveal which emails exist.
        hasher.verify(user.password_hash if user else _DUMMY, password)
        valid = bool(user and user.active)
    except (VerifyMismatchError, InvalidHashError):
        valid = False
    if not valid:
        db.add(LoginAttempt(email=email))
        db.commit()
        raise HTTPException(401, "That email and password don't match.")
    token = secrets.token_urlsafe(32)
    db.execute(delete(LoginAttempt).where(LoginAttempt.email == email))
    db.execute(delete(UserSession).where(UserSession.expires_at < now()))
    db.add(UserSession(token_hash=_digest(token), user_id=user.id,
                       expires_at=now() + timedelta(hours=get_settings().session_hours)))
    return user, token


def sign_out(db: Session, token: str) -> None:
    db.execute(delete(UserSession).where(UserSession.token_hash == _digest(token)))


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(COOKIE)
    user = token and db.scalar(
        select(User).join(UserSession, UserSession.user_id == User.id).where(
            UserSession.token_hash == _digest(token), UserSession.expires_at > now(), User.active))
    if not user:
        raise HTTPException(401, "Sign in to continue.")
    return user


@dataclass
class Scope:
    """Every query for staff or tasks goes through these filters."""
    db: Session
    user: User

    @property
    def is_founder(self) -> bool:
        return self.user.role == "founder"

    def employees(self):
        return true() if self.is_founder else Employee.department_id == self.user.department_id

    def client_ids(self):
        return select(UserClientAccess.client_id).where(UserClientAccess.user_id == self.user.id)

    def tasks(self):
        if self.is_founder:
            return true()
        if not self.user.department_id:
            return false()
        staff = select(Employee.id).where(Employee.department_id == self.user.department_id)
        return Task.assignee_id.in_(staff) & or_(
            Task.client_id.is_(None), Task.client_id.in_(self.client_ids()))

    def employee(self, employee_id: str) -> Employee:
        row = self.db.scalar(select(Employee).where(Employee.id == employee_id, self.employees()))
        if not row:
            raise HTTPException(404, "Employee not found.")
        return row

    def task(self, task_id: str, *, lock: bool = False) -> Task:
        query = select(Task).where(Task.id == task_id, self.tasks())
        if lock:
            query = query.with_for_update().execution_options(populate_existing=True)
        row = self.db.scalar(query)
        if not row:
            raise HTTPException(404, "Task not found.")
        return row

    def check_client(self, client_id: str | None) -> None:
        if client_id and not self.is_founder and client_id not in set(self.db.scalars(self.client_ids())):
            raise HTTPException(404, "Client not found.")


def reader(user: User = Depends(current_user), db: Session = Depends(get_db)) -> Scope:
    return Scope(db, user)


def writer(scope: Scope = Depends(reader)) -> Scope:
    if scope.user.role == "viewer":
        raise HTTPException(403, "Your account is read-only.")
    return scope


def founder(scope: Scope = Depends(reader)) -> Scope:
    if not scope.is_founder:
        raise HTTPException(403, "Only the founder can do this.")
    return scope

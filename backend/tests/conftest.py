"""Tests run against a real PostgreSQL database. Set TEST_DATABASE_URL to an EMPTY, disposable
database: its contents are wiped."""
import json
import os

import pytest

os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://agency:agency@localhost:5432/agency_test")
os.environ.update(COOKIE_SECURE="false", OPENAI_API_KEY="test-key", ANTHROPIC_API_KEY="")

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select, text, update  # noqa: E402

from app import engine, providers  # noqa: E402
from app.db import SessionLocal, engine as database  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Employee, ModelProfile, Task, User  # noqa: E402
from app.security import hasher  # noqa: E402
from app.seed import seed  # noqa: E402
from app.worker import run_one  # noqa: E402

PASSWORD = "correct-horse-battery"
HASH = hasher.hash(PASSWORD)
assert database.url.database.endswith("_test"), "Refusing to wipe a database whose name does not end in _test"


@pytest.fixture(autouse=True)
def fresh_database():
    with database.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE"))
        c.execute(text("CREATE SCHEMA public"))
    command.upgrade(Config("alembic.ini"), "head")
    with SessionLocal() as db:
        seed(db)
        db.execute(update(ModelProfile).values(model="test-model", input_price=1, output_price=10))
        db.add(User(email="founder@example.com", name="Sam", role="founder", password_hash=HASH))
        db.commit()
    yield
    database.dispose()


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


def client_for(email: str) -> TestClient:
    http = TestClient(app, headers={"X-Agency-OS": "1"})
    assert http.post("/api/auth/sign-in", json={"email": email, "password": PASSWORD}).status_code == 200
    return http


@pytest.fixture
def api():
    return client_for("founder@example.com")


@pytest.fixture
def by_title(db):
    def find(title: str) -> Employee:
        return db.scalar(select(Employee).where(Employee.title == title).execution_options(populate_existing=True))
    return find


class Model:
    """Stands in for the model provider. Only tests can reach this."""
    def __init__(self):
        self.replies, self.calls = [], []

    def __call__(self, system, prompt, model, max_tokens):
        self.calls.append((system, prompt))
        reply = self.replies.pop(0) if self.replies else answer()
        if callable(reply):
            reply = reply()
        if isinstance(reply, Exception):
            raise reply
        return providers.Completion(reply if isinstance(reply, str) else json.dumps(reply), 1000, 100)


def answer(output="Done", **extra):
    return {"summary": "Finished", "output": output, "evidence": ["Supplied input"], "delegate": []} | extra


@pytest.fixture
def model(monkeypatch):
    fake = Model()
    monkeypatch.setitem(providers.PROVIDERS, "openai", fake)
    return fake


@pytest.fixture
def work(db):
    """Run queued tasks until nothing is runnable, skipping past retry waits."""
    def go(limit=30):
        for count in range(limit):
            db.execute(update(Task).where(Task.status == "queued", Task.hold_reason.is_(None))
                       .values(run_after=text("now() - interval '1 second'")))
            db.commit()
            if not run_one():
                return count
        raise AssertionError("Work never settled")
    return go


@pytest.fixture
def new_task(api, by_title):
    def make(title="Budget Analyst", **extra):
        body = {"assignee_id": by_title(title).id, "objective": "Do the thing", "approval": "none"} | extra
        response = api.post("/api/tasks", json=body)
        assert response.status_code == 201, response.text
        return response.json()["id"]
    return make


@pytest.fixture
def status(api):
    return lambda task_id: api.get(f"/api/tasks/{task_id}").json()["status"]

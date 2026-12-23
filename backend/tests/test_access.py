import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.main import app
from app.models import Client, Department, Employee, Project, Task, User, UserClientAccess

from .conftest import HASH, client_for


@pytest.fixture
def people(db):
    """A sales manager and a finance viewer; the manager can see one of two clients."""
    dept = {d.code: d.id for d in db.scalars(select(Department))}
    mine, other = Client(name="Mine"), Client(name="Other")
    manager = User(email="sales@example.com", name="Mgr", role="manager", password_hash=HASH, department_id=dept["D04"])
    viewer = User(email="view@example.com", name="View", role="viewer", password_hash=HASH, department_id=dept["D10"])
    db.add_all([mine, other, manager, viewer])
    db.flush()
    db.add(UserClientAccess(user_id=manager.id, client_id=mine.id))
    db.commit()
    return {"mine": mine.id, "other": other.id}


def test_starting_organisation(api, db):
    agents = db.scalars(select(Employee).where(Employee.kind == "ai_agent")).all()
    assert len(agents) == 200 == len({a.title for a in agents}) == len({a.name for a in agents})
    assert all(a.manager_id and a.responsibilities and a.system_prompt for a in agents)
    assert db.scalar(select(func.count()).select_from(Department).where(Department.head_employee_id.is_not(None))) == 10
    assert api.get("/api/overview").json()["agents"] == {"total": 200, "active": 200, "inactive": 0, "working": 0}


def test_everything_needs_sign_in():
    http = TestClient(app)
    open_routes = {"/api/health", "/api/docs", "/api/openapi.json", "/api/docs/oauth2-redirect", "/redoc"}
    paths = app.openapi()["paths"]
    checked = 0
    for path, methods in paths.items():
        if path in open_routes or path.startswith("/api/auth"):
            continue
        for method in methods:
            url = path.replace("{", "").replace("}", "")
            response = http.request(method, url, headers={"X-Agency-OS": "1"}, json={})
            assert response.status_code == 401, (method, path, response.status_code)
            checked += 1
    assert checked > 30


def test_forged_requests_blocked():
    http = TestClient(app)
    assert http.post("/api/auth/sign-in", json={}).status_code == 403


def test_repeated_wrong_passwords_lock_the_account():
    http = TestClient(app, headers={"X-Agency-OS": "1"})
    codes = [http.post("/api/auth/sign-in", json={"email": "founder@example.com", "password": "x"}).status_code
             for _ in range(6)]
    assert codes == [401] * 5 + [429]


def test_sign_out_ends_the_session(api):
    cookie = api.cookies["agency_session"]
    api.post("/api/auth/sign-out")
    assert TestClient(app, cookies={"agency_session": cookie}).get("/api/me").status_code == 401


def test_managers_see_only_their_department_and_clients(api, by_title, people):
    sales, finance = by_title("Proposal Writer").id, by_title("Budget Analyst").id
    for client in ("mine", "other"):
        api.put(f"/api/clients/{people[client]}/access", json={"employee_ids": [sales, finance]})

    def make(agent, client=None):
        return api.post("/api/tasks", json={"assignee_id": agent, "objective": "Some work", "client_id": client}).json()["id"]

    visible = {make(sales), make(sales, people["mine"])}
    hidden = {make(sales, people["other"]), make(finance)}
    mgr = client_for("sales@example.com")
    assert {t["id"] for t in mgr.get("/api/tasks").json()["items"]} == visible
    for task in hidden:
        assert mgr.get(f"/api/tasks/{task}").status_code == 404
        assert mgr.post(f"/api/tasks/{task}/cancel").status_code == 404
    assert [c["name"] for c in mgr.get("/api/clients").json()] == ["Mine"]
    assert len(mgr.get("/api/employees").json()) == 12
    assert mgr.get(f"/api/employees/{finance}").status_code == 404
    assert mgr.get("/api/overview").json()["clients"] == 1
    assert mgr.post("/api/tasks", json={"assignee_id": sales, "objective": "Sneaky", "client_id": people["other"]}).status_code == 404
    assert mgr.post("/api/tasks", json={"assignee_id": finance, "objective": "Sneaky"}).status_code == 404
    assert mgr.post("/api/tasks", json={"assignee_id": sales, "objective": "Sneaky", "depends_on": list(hidden)[:1]}).status_code == 404


def test_only_the_founder_changes_the_company(by_title, people):
    agent = by_title("Proposal Writer").id
    for email in ("sales@example.com", "view@example.com"):
        http = client_for(email)
        for method, path, body in (
            ("post", "/api/settings/pause", {"paused": True}), ("get", "/api/settings", None),
            ("get", "/api/audit", None), ("post", f"/api/employees/{agent}/clone", None),
            ("delete", f"/api/employees/{agent}", None), ("post", "/api/clients", {"name": "X"}),
            ("post", "/api/departments", {"name": "X"})):
            assert http.request(method, path, json=body).status_code == 403, (email, path)


def test_viewers_cannot_change_work(api, by_title, people):
    finance = by_title("Budget Analyst").id
    task = api.post("/api/tasks", json={"assignee_id": finance, "objective": "Some work"}).json()["id"]
    http = client_for("view@example.com")
    assert http.get(f"/api/tasks/{task}").status_code == 200
    assert http.post(f"/api/tasks/{task}/cancel").status_code == 403
    assert http.post("/api/tasks", json={"assignee_id": finance, "objective": "Some work"}).status_code == 403


def test_database_refuses_to_mix_clients(db, by_title, people):
    project = Project(client_id=people["other"], name="Theirs")
    db.add(project)
    db.commit()
    db.add(Task(assignee_id=by_title("Budget Analyst").id, objective="Mix", status="queued",
                client_id=people["mine"], project_id=project.id))
    with pytest.raises(IntegrityError):
        db.commit()


def test_tasks_cannot_depend_on_another_clients_work(api, by_title, people):
    agent = by_title("Budget Analyst").id
    for client in ("mine", "other"):
        api.put(f"/api/clients/{people[client]}/access", json={"employee_ids": [agent]})
    first = api.post("/api/tasks", json={"assignee_id": agent, "objective": "First", "client_id": people["mine"]}).json()["id"]
    for client in (people["other"], None):
        response = api.post("/api/tasks", json={
            "assignee_id": agent, "objective": "Second", "client_id": client, "depends_on": [first]})
        assert response.status_code == 422


@pytest.mark.parametrize("statement", ["DELETE FROM audit_events", "UPDATE audit_events SET action='x'",
                                       "TRUNCATE audit_events"])
def test_audit_trail_cannot_be_rewritten(db, statement):
    with pytest.raises(DBAPIError, match="append-only"):
        db.execute(text(statement))


def employee_body(api, employee_id, **changes):
    e = api.get(f"/api/employees/{employee_id}").json()
    keys = ("name", "title", "department_id", "subdepartment", "manager_id", "seniority", "job_description",
            "responsibilities", "skills", "system_prompt", "input_schema", "output_schema", "model_profile_id", "active",
            "can_delegate", "always_review", "max_concurrent", "monthly_token_limit", "delegate_department_ids")
    return {k: e[k] for k in keys} | changes


def test_employee_lifecycle(api, by_title):
    source = by_title("Budget Analyst")
    clone = api.post(f"/api/employees/{source.id}/clone").json()["id"]
    data = api.get(f"/api/employees/{clone}").json()
    assert data["code"] == "AGT-0201" and not data["active"]
    assert api.put(f"/api/employees/{clone}", json=employee_body(api, clone, title="Budget Analyst")).status_code == 409
    body = employee_body(api, clone, title="Grants Analyst", active=True)
    assert api.put(f"/api/employees/{clone}", json=body).status_code == 200
    assert api.put(f"/api/employees/{clone}", json=body | {"output_schema": {"type": "nope"}}).status_code == 422
    assert api.delete(f"/api/employees/{clone}").status_code == 204
    assert api.get("/api/overview").json()["agents"]["total"] == 200


def test_reporting_loops_rejected(api, by_title):
    boss, report = by_title("Chief Sales Officer"), by_title("Proposal Writer")
    for manager in (boss, report):
        response = api.put(f"/api/employees/{boss.id}", json=employee_body(api, boss.id, manager_id=manager.id))
        assert response.status_code == 422 and "loop" in response.json()["detail"]


def test_delete_protects_teams_and_history(api, by_title, new_task):
    new_task("Budget Analyst")
    assert "report to" in api.delete(f"/api/employees/{by_title('Chief Sales Officer').id}").json()["detail"]
    assert "Deactivate" in api.delete(f"/api/employees/{by_title('Budget Analyst').id}").json()["detail"]


def test_score_needs_three_ratings_and_ignores_volume(api, model, work, new_task, by_title):
    agent = by_title("Budget Analyst").id
    for n in range(3):
        assert (api.get(f"/api/employees/{agent}").json()["stats"] or {}).get("score") is None
        task = new_task(approval="before_finish")
        work()
        api.post(f"/api/tasks/{task}/approve", json={"quality_score": 80})
    assert api.get(f"/api/employees/{agent}").json()["stats"]["score"] == 90
    for n in range(5):
        new_task()
    work()
    assert api.get(f"/api/employees/{agent}").json()["stats"]["score"] == 90


def test_api_never_returns_provider_keys(api):
    body = api.get("/api/settings").text
    assert "test-key" not in body and '"openai":true' in body

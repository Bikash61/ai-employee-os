from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import delete, func, select
from sqlalchemy.orm import joinedload

from .. import engine
from .. import schemas as s
from ..audit import record
from ..models import (
    AgentClientAccess, AuditEvent, Client, Employee, Escalation, Project, Run, Task, TaskDependency,
    TASK_STATUSES,
)
from ..security import Scope, founder, now, reader, writer

router = APIRouter(tags=["work"])


def summary(t: Task) -> dict:
    return {"id": t.id, "number": t.number, "objective": t.objective, "status": t.status, "priority": t.priority,
            "deadline": t.deadline, "overdue": bool(t.deadline and t.deadline < now()
                                                    and t.status not in ("completed", "cancelled")),
            "hold_reason": t.hold_reason if t.status == "queued" else None, "parent_id": t.parent_id,
            "assignee": {"id": t.assignee.id, "code": t.assignee.code, "name": t.assignee.name,
                         "title": t.assignee.title},
            "client": t.client.name if t.client else None, "created_at": t.created_at}


def rows(scope: Scope, *where, order=None, limit=100, offset=0) -> list[dict]:
    query = (select(Task).options(joinedload(Task.assignee), joinedload(Task.client)).where(scope.tasks(), *where)
             .order_by(order if order is not None else Task.created_at.desc()).limit(limit).offset(offset))
    return [summary(t) for t in scope.db.scalars(query)]


@router.get("/tasks")
def list_tasks(scope: Scope = Depends(reader), status: str | None = None, q: str = Query("", max_length=100),
               limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    where = []
    if status == "needs_you":
        where.append(Task.status.in_(("awaiting_start", "awaiting_review", "failed")))
    elif status == "open":
        where.append(Task.status.in_(("blocked", "queued", "running", "waiting_on_subtasks")))
    elif status in TASK_STATUSES:
        where.append(Task.status == status)
    if q:
        where.append(Task.objective.icontains(q, autoescape=True))
    total = scope.db.scalar(select(func.count()).select_from(Task).where(scope.tasks(), *where))
    return {"total": total, "items": rows(scope, *where, limit=limit, offset=offset)}


@router.post("/tasks", status_code=201)
def create_task(body: s.TaskIn, scope: Scope = Depends(writer)):
    scope.check_client(body.client_id)
    for dep in body.depends_on:
        scope.task(dep)
    values = body.model_dump(exclude={"assignee_id"})
    task = engine.create_task(scope.db, scope.user, assignee=scope.employee(body.assignee_id), **values)
    scope.db.commit()
    return {"id": task.id}


@router.get("/tasks/{task_id}")
def get_task(task_id: str, scope: Scope = Depends(reader)):
    db, t = scope.db, scope.task(task_id)
    manager = db.get(Employee, t.reporting_manager_id) if t.reporting_manager_id else None
    project = db.get(Project, t.project_id) if t.project_id else None
    deps = select(TaskDependency.depends_on_id).where(TaskDependency.task_id == t.id)
    runs = db.scalars(select(Run).where(Run.task_id == t.id).order_by(Run.started_at))
    events = db.scalars(select(AuditEvent).where(AuditEvent.entity_type == "tasks", AuditEvent.entity_id == t.id)
                        .order_by(AuditEvent.id))
    escalation = db.scalar(select(Escalation).where(Escalation.task_id == t.id, Escalation.resolved_at.is_(None))
                           .order_by(Escalation.created_at.desc()).limit(1))
    return summary(t) | {
        "instructions": t.instructions, "input_data": t.input_data, "expected_output": t.expected_output,
        "approval": t.approval, "result": t.result, "evidence": t.evidence, "quality_score": t.quality_score,
        "feedback": t.feedback, "rework_count": t.rework_count, "client_id": t.client_id,
        "project": project.name if project else None, "completed_at": t.completed_at,
        "reporting_manager": f"{manager.name}, {manager.title}" if manager else None,
        "escalation": escalation.reason if escalation else None,
        "parent": next(iter(rows(scope, Task.id == t.parent_id)), None) if t.parent_id else None,
        "subtasks": rows(scope, Task.parent_id == t.id, order=Task.number),
        "depends_on": rows(scope, Task.id.in_(deps), order=Task.number),
        "runs": [{"id": r.id, "status": r.status, "provider": r.provider, "model": r.model, "error": r.error,
                  "input_tokens": r.input_tokens, "output_tokens": r.output_tokens, "cost_usd": r.cost_usd,
                  "started_at": r.started_at, "finished_at": r.finished_at} for r in runs],
        "events": [{"id": e.id, "at": e.created_at, "actor": e.actor_name, "action": e.action, "detail": e.detail}
                   for e in events]}


def _act(scope: Scope, task_id: str, action, *args) -> dict:
    engine.lock_graph(scope.db)
    task = scope.task(task_id, lock=True)
    action(scope.db, scope.user, task, *args)
    scope.db.commit()
    return {"status": task.status}


@router.post("/tasks/{task_id}/approve")
def approve(task_id: str, body: s.ApproveIn, scope: Scope = Depends(writer)):
    return _act(scope, task_id, engine.approve, body.quality_score)


@router.post("/tasks/{task_id}/request-changes")
def request_changes(task_id: str, body: s.ChangesIn, scope: Scope = Depends(writer)):
    return _act(scope, task_id, engine.request_changes, body.feedback)


@router.post("/tasks/{task_id}/retry")
def retry(task_id: str, scope: Scope = Depends(writer)):
    return _act(scope, task_id, engine.retry)


@router.post("/tasks/{task_id}/cancel")
def cancel(task_id: str, scope: Scope = Depends(writer)):
    return _act(scope, task_id, engine.cancel)


@router.post("/tasks/{task_id}/reassign")
def reassign(task_id: str, body: s.ReassignIn, scope: Scope = Depends(writer)):
    return _act(scope, task_id, engine.reassign, scope.employee(body.assignee_id))


# ---------- Clients and projects ----------

@router.get("/clients")
def list_clients(scope: Scope = Depends(reader)):
    query = select(Client).order_by(Client.name)
    if not scope.is_founder:
        query = query.where(Client.id.in_(scope.client_ids()))
    clients = list(scope.db.scalars(query))
    ids = [c.id for c in clients]
    projects = list(scope.db.scalars(select(Project).where(Project.client_id.in_(ids)).order_by(Project.name)))
    access = scope.db.execute(select(AgentClientAccess.client_id, AgentClientAccess.employee_id).join(
        Employee, Employee.id == AgentClientAccess.employee_id).where(
        AgentClientAccess.client_id.in_(ids), scope.employees())).all()
    return [{"id": c.id, "name": c.name, "industry": c.industry, "active": c.active,
             "projects": [{"id": p.id, "name": p.name} for p in projects if p.client_id == c.id],
             "agent_ids": [e for cid, e in access if cid == c.id]} for c in clients]


def _client(scope: Scope, client_id: str) -> Client:
    row = scope.db.get(Client, client_id)
    if not row:
        raise HTTPException(404, "Client not found.")
    return row


def _save_client(scope: Scope, client: Client, body: s.ClientIn, action: str) -> dict:
    if scope.db.scalar(select(Client.id).where(Client.name == body.name, Client.id != client.id)):
        raise HTTPException(409, "A client with that name already exists.")
    for key, value in body.model_dump().items():
        setattr(client, key, value)
    scope.db.add(client)
    scope.db.flush()
    record(scope.db, scope.user, action, client, name=client.name)
    scope.db.commit()
    return {"id": client.id}


@router.post("/clients", status_code=201)
def create_client(body: s.ClientIn, scope: Scope = Depends(founder)):
    return _save_client(scope, Client(), body, "client.created")


@router.put("/clients/{client_id}")
def update_client(client_id: str, body: s.ClientIn, scope: Scope = Depends(founder)):
    return _save_client(scope, _client(scope, client_id), body, "client.updated")


@router.post("/clients/{client_id}/projects", status_code=201)
def create_project(client_id: str, body: s.ProjectIn, scope: Scope = Depends(founder)):
    client = _client(scope, client_id)
    project = Project(client_id=client.id, name=body.name)
    scope.db.add(project)
    scope.db.flush()
    record(scope.db, scope.user, "project.created", project, name=project.name, client=client.name)
    scope.db.commit()
    return {"id": project.id}


@router.put("/clients/{client_id}/access")
def set_access(client_id: str, body: s.AccessIn, scope: Scope = Depends(founder)):
    """Replace the list of agents allowed to work with this client's data."""
    client = _client(scope, client_id)
    known = set(scope.db.scalars(select(Employee.id).where(
        Employee.id.in_(body.employee_ids), Employee.kind == "ai_agent")))
    scope.db.execute(delete(AgentClientAccess).where(AgentClientAccess.client_id == client.id))
    scope.db.add_all(AgentClientAccess(client_id=client.id, employee_id=e) for e in known)
    record(scope.db, scope.user, "client.access_changed", client, name=client.name, agents=len(known))
    scope.db.commit()
    return {"agents": len(known)}

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, or_, select, text

from .. import schemas as s
from ..audit import record
from ..models import (
    AgentClientAccess, AgentTemplate, Department, DepartmentLink, Employee, ModelProfile, Run, Task, new_id,
)
from ..security import Scope, founder, reader
from ..stats import performance

router = APIRouter(tags=["organisation"])

PROFILE_FIELDS = ("job_description", "responsibilities", "skills", "tools", "system_prompt", "input_schema",
                  "output_schema", "model_profile_id", "max_concurrent", "monthly_token_limit")
CLONE_FIELDS = PROFILE_FIELDS + ("department_id", "subdepartment", "seniority", "can_delegate", "always_review")


def brief(e: Employee) -> dict:
    return {"id": e.id, "code": e.code, "name": e.name, "title": e.title, "kind": e.kind, "active": e.active,
            "seniority": e.seniority, "department_id": e.department_id, "subdepartment": e.subdepartment,
            "manager_id": e.manager_id}


# ---------- Departments ----------

@router.get("/departments")
def list_departments(scope: Scope = Depends(reader)):
    counts = dict(scope.db.execute(select(Employee.department_id, func.count()).where(
        Employee.kind == "ai_agent", Employee.active).group_by(Employee.department_id)).all())
    open_tasks = dict(scope.db.execute(select(Employee.department_id, func.count()).join(
        Task, Task.assignee_id == Employee.id).where(
        Task.status.not_in(("completed", "cancelled")), scope.tasks()).group_by(Employee.department_id)).all())
    query = select(Department).order_by(Department.code)
    if not scope.is_founder:
        query = query.where(Department.id == scope.user.department_id)
    heads = {e.id: e for e in scope.db.scalars(select(Employee).where(
        Employee.id.in_(select(Department.head_employee_id))))}
    return [{"id": d.id, "code": d.code, "name": d.name, "mission": d.mission, "active": d.active,
             "head": brief(heads[d.head_employee_id]) if d.head_employee_id else None,
             "active_agents": counts.get(d.id, 0), "open_tasks": open_tasks.get(d.id, 0)}
            for d in scope.db.scalars(query)]


def _save_department(scope: Scope, dept: Department, body: s.DepartmentIn) -> None:
    clash = scope.db.scalar(select(Department.id).where(Department.name == body.name, Department.id != dept.id))
    if clash:
        raise HTTPException(409, "Another department already has that name.")
    if body.head_employee_id and not scope.db.get(Employee, body.head_employee_id):
        raise HTTPException(422, "That employee no longer exists.")
    for key, value in body.model_dump().items():
        setattr(dept, key, value)


@router.post("/departments", status_code=201)
def create_department(body: s.DepartmentIn, scope: Scope = Depends(founder)):
    scope.db.execute(text("SELECT pg_advisory_xact_lock(7202)"))
    codes = [int(c[1:]) for c in scope.db.scalars(select(Department.code)) if c[1:].isdigit()]
    dept = Department(code=f"D{max(codes, default=0) + 1:02d}")
    _save_department(scope, dept, body)
    scope.db.add(dept)
    scope.db.flush()
    record(scope.db, scope.user, "department.created", dept, name=dept.name)
    scope.db.commit()
    return {"id": dept.id}


@router.put("/departments/{dept_id}")
def update_department(dept_id: str, body: s.DepartmentIn, scope: Scope = Depends(founder)):
    dept = scope.db.get(Department, dept_id)
    if not dept:
        raise HTTPException(404, "Department not found.")
    before = dept.head_employee_id
    _save_department(scope, dept, body)
    record(scope.db, scope.user, "department.updated", dept, name=dept.name,
           head_changed=before != dept.head_employee_id)
    scope.db.commit()
    return {"id": dept.id}


# ---------- Employees ----------

@router.get("/employees")
def list_employees(scope: Scope = Depends(reader)):
    stats = performance(scope.db, scope.employees())
    rows = scope.db.scalars(select(Employee).where(scope.employees()).order_by(Employee.code))
    return [brief(e) | {"stats": stats.get(e.id)} for e in rows]


@router.get("/employees/{employee_id}")
def get_employee(employee_id: str, scope: Scope = Depends(reader)):
    db, e = scope.db, scope.employee(employee_id)
    reports = db.scalars(select(Employee).where(Employee.manager_id == e.id, scope.employees()).order_by(Employee.code))
    tasks = db.scalars(select(Task).where(Task.assignee_id == e.id, scope.tasks())
                       .order_by(Task.created_at.desc()).limit(25))
    runs = db.execute(select(Run, Task.number, Task.objective).join(Task, Task.id == Run.task_id).where(
        Run.employee_id == e.id, scope.tasks()).order_by(Run.started_at.desc()).limit(25))
    data = brief(e) | {f: getattr(e, f) for f in PROFILE_FIELDS} | {
        "can_delegate": e.can_delegate, "always_review": e.always_review,
        "department": e.department.name if e.department else None,
        "manager": brief(e.manager) if e.manager else None,
        "model_profile": e.model_profile.name if e.model_profile else None,
        "reports": [brief(r) for r in reports],
        "delegate_department_ids": list(db.scalars(select(DepartmentLink.department_id).where(
            DepartmentLink.employee_id == e.id))),
        "stats": performance(db, Employee.id == e.id).get(e.id),
        "tasks": [{"id": t.id, "number": t.number, "objective": t.objective, "status": t.status} for t in tasks],
        "runs": [{"id": r.id, "task_id": r.task_id, "task_number": n, "objective": o, "status": r.status,
                  "model": r.model, "tokens": r.input_tokens + r.output_tokens, "cost_usd": r.cost_usd,
                  "error": r.error, "started_at": r.started_at, "finished_at": r.finished_at} for r, n, o in runs]}
    return data


def _check_manager(scope: Scope, employee: Employee, manager_id: str) -> None:
    """Reject reporting lines that loop back on themselves."""
    manager = scope.db.get(Employee, manager_id)
    if not manager:
        raise HTTPException(422, "Choose who this employee reports to.")
    step = manager
    while step:
        if step.id == employee.id:
            raise HTTPException(422, f"{manager.name} already reports up to {employee.name}, so that would make a loop.")
        step = scope.db.get(Employee, step.manager_id) if step.manager_id else None


def _save_employee(scope: Scope, e: Employee, body: s.EmployeeIn) -> None:
    db = scope.db
    if db.scalar(select(Employee.id).where(func.lower(Employee.title) == body.title.lower(), Employee.id != e.id)):
        raise HTTPException(409, "Another employee already holds that position. Give this one a unique job title.")
    if body.department_id and not db.get(Department, body.department_id):
        raise HTTPException(422, "That department no longer exists.")
    if body.model_profile_id and not db.get(ModelProfile, body.model_profile_id):
        raise HTTPException(422, "That model setup no longer exists.")
    _check_manager(scope, e, body.manager_id)
    for key, value in body.model_dump(exclude={"delegate_department_ids"}).items():
        setattr(e, key, value)


def _save_links(scope: Scope, e: Employee, department_ids: list[str]) -> None:
    scope.db.execute(delete(DepartmentLink).where(DepartmentLink.employee_id == e.id))
    known = set(scope.db.scalars(select(Department.id).where(Department.id.in_(department_ids))))
    scope.db.add_all(DepartmentLink(employee_id=e.id, department_id=d) for d in known)


def _lock_org(scope: Scope) -> None:
    # One organisation change at a time, so two edits cannot combine into a loop or a duplicate code.
    scope.db.execute(text("SELECT pg_advisory_xact_lock(7202)"))


def _new_employee(scope: Scope) -> Employee:
    number = scope.db.scalar(text("SELECT nextval('employee_code_seq')"))
    return Employee(id=new_id(), code=f"AGT-{number:04d}")


@router.post("/employees", status_code=201)
def create_employee(body: s.EmployeeIn, scope: Scope = Depends(founder)):
    _lock_org(scope)
    e = _new_employee(scope)
    _save_employee(scope, e, body)
    scope.db.add(e)
    scope.db.flush()
    _save_links(scope, e, body.delegate_department_ids)
    record(scope.db, scope.user, "employee.created", e, code=e.code, title=e.title)
    scope.db.commit()
    return {"id": e.id}


@router.put("/employees/{employee_id}")
def update_employee(employee_id: str, body: s.EmployeeIn, scope: Scope = Depends(founder)):
    _lock_org(scope)
    e = scope.employee(employee_id)
    if e.kind == "human":
        raise HTTPException(422, "The founder's position can't be edited here.")
    before = {k: getattr(e, k) for k in body.model_dump() if hasattr(e, k)}
    _save_employee(scope, e, body)
    _save_links(scope, e, body.delegate_department_ids)
    changed = [k for k, v in before.items() if getattr(e, k) != v]
    record(scope.db, scope.user, "employee.updated", e, code=e.code, changed=changed)
    scope.db.commit()
    return {"id": e.id}


@router.post("/employees/{employee_id}/clone", status_code=201)
def clone_employee(employee_id: str, scope: Scope = Depends(founder)):
    _lock_org(scope)
    source = scope.employee(employee_id)
    if source.kind == "human":
        raise HTTPException(422, "Only AI employees can be cloned.")
    e = _new_employee(scope)
    for key in CLONE_FIELDS:
        setattr(e, key, getattr(source, key))
    # A clone is a new identity: it starts switched off, with no client access, until you review it.
    e.name, e.active, e.manager_id = f"{source.name} (copy)"[:120], False, source.manager_id
    e.title = f"{source.title[:140]} (copy {e.code[4:]})"
    scope.db.add(e)
    scope.db.flush()
    record(scope.db, scope.user, "employee.cloned", e, code=e.code, source=source.code)
    scope.db.commit()
    return {"id": e.id}


@router.post("/employees/{employee_id}/active")
def set_active(employee_id: str, body: s.ActiveIn, scope: Scope = Depends(founder)):
    e = scope.employee(employee_id)
    if e.kind == "human":
        raise HTTPException(422, "The founder can't be deactivated.")
    e.active = body.active
    record(scope.db, scope.user, "employee.activated" if body.active else "employee.deactivated", e, code=e.code)
    scope.db.commit()
    return {"active": e.active}


@router.delete("/employees/{employee_id}", status_code=204)
def delete_employee(employee_id: str, scope: Scope = Depends(founder)):
    _lock_org(scope)
    db, e = scope.db, scope.employee(employee_id)
    if e.kind == "human":
        raise HTTPException(422, "The founder can't be deleted.")
    if db.scalar(select(Employee.id).where(Employee.manager_id == e.id).limit(1)):
        raise HTTPException(409, f"People still report to {e.name}. Move them to another manager first.")
    if db.scalar(select(Task.id).where(or_(Task.assignee_id == e.id, Task.reporting_manager_id == e.id)).limit(1)):
        raise HTTPException(409, f"{e.name} has work history, which is kept for the audit trail. Deactivate instead.")
    record(db, scope.user, "employee.deleted", e, code=e.code, title=e.title)
    db.execute(delete(AgentClientAccess).where(AgentClientAccess.employee_id == e.id))
    db.delete(e)
    db.commit()


# ---------- Templates ----------

@router.get("/templates")
def list_templates(scope: Scope = Depends(reader)):
    return [{"id": t.id, "name": t.name, "config": t.config}
            for t in scope.db.scalars(select(AgentTemplate).order_by(AgentTemplate.name))]


@router.post("/templates", status_code=201)
def create_template(body: s.TemplateIn, scope: Scope = Depends(founder)):
    if scope.db.scalar(select(AgentTemplate.id).where(AgentTemplate.name == body.name)):
        raise HTTPException(409, "A template with that name already exists.")
    e = scope.employee(body.employee_id)
    fields = [f for f in CLONE_FIELDS if f not in ("department_id", "subdepartment", "tools")]
    template = AgentTemplate(name=body.name, config={f: getattr(e, f) for f in fields})
    scope.db.add(template)
    scope.db.flush()
    record(scope.db, scope.user, "template.created", template, name=template.name)
    scope.db.commit()
    return {"id": template.id}


@router.delete("/templates/{template_id}", status_code=204)
def delete_template(template_id: str, scope: Scope = Depends(founder)):
    template = scope.db.get(AgentTemplate, template_id)
    if not template:
        raise HTTPException(404, "Template not found.")
    record(scope.db, scope.user, "template.deleted", template, name=template.name)
    scope.db.delete(template)
    scope.db.commit()

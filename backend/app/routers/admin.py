from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import case, delete, func, select
from sqlalchemy.orm import Session

from .. import engine, providers
from .. import schemas as s
from ..audit import record
from ..config import get_settings
from ..db import get_db
from ..models import (
    AuditEvent, Client, Department, Employee, ModelProfile, Project, Run, Task, User, UserClientAccess,
    UserSession,
)
from ..security import COOKIE, Scope, founder, hasher, reader, sign_in, sign_out
from .work import rows

router = APIRouter()


# ---------- Sign-in ----------

@router.post("/auth/sign-in", tags=["sign-in"])
def login(body: s.SignIn, response: Response, db: Session = Depends(get_db)):
    user, token = sign_in(db, body.email, body.password)
    record(db, user, "user.signed_in", user)
    db.commit()
    settings = get_settings()
    response.set_cookie(COOKIE, token, max_age=settings.session_hours * 3600, httponly=True,
                        secure=settings.cookie_secure, samesite="strict", path="/")
    return {"name": user.name}


@router.post("/auth/sign-out", status_code=204, tags=["sign-in"])
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    if token := request.cookies.get(COOKIE):
        sign_out(db, token)
        db.commit()
    response.delete_cookie(COOKIE, path="/")


@router.get("/me", tags=["sign-in"])
def me(scope: Scope = Depends(reader)):
    settings = engine.company(scope.db)
    return {"name": scope.user.name, "email": scope.user.email, "role": scope.user.role,
            "company": settings.name, "paused": settings.paused}


# ---------- Overview ----------

@router.get("/overview", tags=["overview"])
def overview(scope: Scope = Depends(reader)):
    db = scope.db
    agents = db.execute(select(
        func.count(), func.count(case((Employee.active, 1)))).where(
        Employee.kind == "ai_agent", scope.employees())).one()
    statuses = dict(db.execute(select(Task.status, func.count()).where(scope.tasks()).group_by(Task.status)).all())
    running = db.scalar(select(func.count(func.distinct(Task.assignee_id))).where(
        Task.status == "running", scope.tasks()))
    visible = select(Task.id).where(scope.tasks())
    month = db.execute(select(
        func.count(case((Run.status == "failed", 1))),
        func.coalesce(func.sum(Run.input_tokens + Run.output_tokens), 0), func.sum(Run.cost_usd),
        func.count(case((Run.cost_usd.is_(None) & (Run.input_tokens > 0), 1)))).where(
        Run.started_at >= engine.month_start(), Run.task_id.in_(visible))).one()
    departments = db.execute(select(
        Department.id, Department.code, Department.name,
        func.count(case((Task.status.in_(("queued", "blocked", "waiting_on_subtasks")), 1))).label("waiting"),
        func.count(case((Task.status == "running", 1))).label("running"),
        func.count(case((Task.status.in_(("awaiting_start", "awaiting_review")), 1))).label("review"),
        func.count(case((Task.status == "failed", 1))).label("failed"),
        func.count(case((Task.status == "completed", 1))).label("completed"),
    ).join(Employee, Employee.department_id == Department.id).outerjoin(
        Task, (Task.assignee_id == Employee.id) & scope.tasks()).where(scope.employees())
        .group_by(Department.id).order_by(Department.code)).mappings().all()
    clients = select(func.count()).select_from(Client).where(Client.active)
    projects = select(func.count()).select_from(Project).where(Project.active)
    if not scope.is_founder:
        clients = clients.where(Client.id.in_(scope.client_ids()))
        projects = projects.where(Project.client_id.in_(scope.client_ids()))
    attention = Task.status.in_(("awaiting_start", "awaiting_review", "failed"))
    held = db.execute(select(Task.hold_reason, func.count()).where(
        Task.status == "queued", Task.hold_reason.is_not(None), scope.tasks()).group_by(Task.hold_reason)
        .order_by(func.count().desc()).limit(5)).all()
    return {
        "agents": {"total": agents[0], "active": agents[1], "inactive": agents[0] - agents[1], "working": running},
        "tasks": statuses,
        "needs_you": rows(scope, attention, order=Task.priority, limit=8),
        "needs_you_total": sum(statuses.get(k, 0) for k in ("awaiting_start", "awaiting_review", "failed")),
        "held": [{"reason": r, "count": c} for r, c in held],
        "recent": rows(scope, Task.status == "completed", order=Task.completed_at.desc(), limit=6),
        "month": {"failed_runs": month[0], "tokens": month[1], "cost_usd": month[2], "unpriced_runs": month[3],
                  "token_limit": engine.company(db).monthly_token_limit if scope.is_founder else None},
        "departments": [dict(d) for d in departments],
        "clients": db.scalar(clients), "projects": db.scalar(projects)}


# ---------- Settings ----------

@router.get("/settings", tags=["settings"])
def get_all(scope: Scope = Depends(founder)):
    db, c = scope.db, engine.company(scope.db)
    used = dict(db.execute(select(Employee.model_profile_id, func.count()).group_by(Employee.model_profile_id)).all())
    access = db.execute(select(UserClientAccess.user_id, UserClientAccess.client_id)).all()
    return {
        "company": {"name": c.name, "paused": c.paused, "monthly_token_limit": c.monthly_token_limit,
                    "tokens_this_month": engine.tokens_this_month(db)},
        "providers": {name: providers.has_key(name) for name in providers.PROVIDERS},
        "models": [{"id": m.id, "name": m.name, "description": m.description, "provider": m.provider,
                    "model": m.model, "max_output_tokens": m.max_output_tokens,
                    "input_price": float(m.input_price) if m.input_price is not None else None,
                    "output_price": float(m.output_price) if m.output_price is not None else None,
                    "fallback_id": m.fallback_id, "agents": used.get(m.id, 0)}
                   for m in db.scalars(select(ModelProfile).order_by(ModelProfile.name))],
        "users": [{"id": u.id, "name": u.name, "email": u.email, "role": u.role, "active": u.active,
                   "department_id": u.department_id, "client_ids": [c for uid, c in access if uid == u.id]}
                  for u in db.scalars(select(User).order_by(User.created_at))]}


@router.put("/settings/company", tags=["settings"])
def update_company(body: s.CompanyIn, scope: Scope = Depends(founder)):
    c = engine.company(scope.db)
    c.name, c.monthly_token_limit = body.name, body.monthly_token_limit
    record(scope.db, scope.user, "company.updated", c, **body.model_dump())
    scope.db.commit()
    return body


@router.post("/settings/pause", tags=["settings"])
def pause(body: s.PauseIn, scope: Scope = Depends(founder)):
    """Emergency stop: no new run starts while paused. Runs already with the model finish."""
    c = engine.company(scope.db)
    c.paused = body.paused
    record(scope.db, scope.user, "company.paused" if body.paused else "company.resumed", c)
    scope.db.commit()
    return body


def _save_model(scope: Scope, profile: ModelProfile, body: s.ModelProfileIn) -> dict:
    if scope.db.scalar(select(ModelProfile.id).where(ModelProfile.name == body.name, ModelProfile.id != profile.id)):
        raise HTTPException(409, "A model setup with that name already exists.")
    if body.fallback_id and (body.fallback_id == profile.id or not scope.db.get(ModelProfile, body.fallback_id)):
        raise HTTPException(422, "Choose a different model setup as the backup.")
    for key, value in body.model_dump().items():
        setattr(profile, key, value)
    scope.db.add(profile)
    scope.db.flush()
    record(scope.db, scope.user, "model.saved", profile, name=body.name, provider=body.provider, model=body.model)
    scope.db.commit()
    return {"id": profile.id}


@router.get("/settings/providers/{provider}/models", tags=["settings"])
def provider_models(provider: str, scope: Scope = Depends(founder)):
    """The models this server's key can use, straight from the provider."""
    if provider not in providers.PROVIDERS:
        raise HTTPException(404, "Provider not found.")
    if not providers.has_key(provider):
        raise HTTPException(409, "No API key is set on the server for this provider.")
    scope.db.close()
    try:
        return {"models": providers.list_models(provider)}
    except providers.ProviderError as exc:
        raise HTTPException(502, str(exc)) from exc


@router.post("/settings/models", status_code=201, tags=["settings"])
def create_model(body: s.ModelProfileIn, scope: Scope = Depends(founder)):
    return _save_model(scope, ModelProfile(), body)


@router.put("/settings/models/{model_id}", tags=["settings"])
def update_model(model_id: str, body: s.ModelProfileIn, scope: Scope = Depends(founder)):
    profile = scope.db.get(ModelProfile, model_id)
    if not profile:
        raise HTTPException(404, "Model setup not found.")
    return _save_model(scope, profile, body)


@router.post("/settings/users", status_code=201, tags=["settings"])
def create_user(body: s.UserIn, scope: Scope = Depends(founder)):
    db, email = scope.db, body.email.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(409, "Someone already signs in with that email.")
    if body.role != "founder" and not (body.department_id and db.get(Department, body.department_id)):
        raise HTTPException(422, "Choose the department this person can see.")
    user = User(email=email, name=body.name, role=body.role, password_hash=hasher.hash(body.password),
                department_id=None if body.role == "founder" else body.department_id)
    db.add(user)
    db.flush()
    known = db.scalars(select(Client.id).where(Client.id.in_(body.client_ids)))
    db.add_all(UserClientAccess(user_id=user.id, client_id=c) for c in known)
    record(db, scope.user, "user.created", user, email=email, role=body.role)
    db.commit()
    return {"id": user.id}


@router.post("/settings/users/{user_id}/active", tags=["settings"])
def set_user_active(user_id: str, body: s.ActiveIn, scope: Scope = Depends(founder)):
    user = scope.db.get(User, user_id)
    if not user:
        raise HTTPException(404, "Person not found.")
    if user.id == scope.user.id:
        raise HTTPException(422, "You can't switch off your own account.")
    user.active = body.active
    scope.db.execute(delete(UserSession).where(UserSession.user_id == user.id))
    record(scope.db, scope.user, "user.activated" if body.active else "user.deactivated", user, email=user.email)
    scope.db.commit()
    return {"active": user.active}


@router.get("/audit", tags=["security"])
def audit(scope: Scope = Depends(founder), before: int | None = None, limit: int = Query(50, ge=1, le=200)):
    query = select(AuditEvent).order_by(AuditEvent.id.desc()).limit(limit)
    if before:
        query = query.where(AuditEvent.id < before)
    return [{"id": e.id, "at": e.created_at, "actor": e.actor_name, "actor_type": e.actor_type, "action": e.action,
             "entity_type": e.entity_type, "entity_id": e.entity_id, "detail": e.detail}
            for e in scope.db.scalars(query)]

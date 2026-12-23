"""Database schema. Rules that must never be broken are database constraints,
not just application checks."""
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger, Boolean, CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint,
    Index, Integer, Numeric, String, Text, UniqueConstraint, func, text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def new_id() -> str:
    return str(uuid.uuid4())


def pk() -> Mapped[str]:
    return mapped_column(String(36), primary_key=True, default=new_id)


def fk(target: str, *, nullable: bool = True, ondelete: str | None = None) -> Mapped[Any]:
    return mapped_column(String(36), ForeignKey(target, ondelete=ondelete), nullable=nullable, index=True)


def created() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


def ts() -> Mapped[datetime | None]:
    return mapped_column(DateTime(timezone=True), nullable=True)


def one_of(column: str, *values: str, name: str) -> CheckConstraint:
    return CheckConstraint(f"{column} IN ({', '.join(repr(v) for v in values)})", name=name)


# ---------- People who sign in ----------

class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = pk()
    email: Mapped[str] = mapped_column(String(255), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))
    department_id: Mapped[str | None] = fk("departments.id")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = created()
    __table_args__ = (
        one_of("role", "founder", "manager", "viewer", name="user_role"),
        CheckConstraint("role = 'founder' OR department_id IS NOT NULL", name="user_scope"),
    )


class UserSession(Base):
    __tablename__ = "user_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = fk("users.id", nullable=False, ondelete="CASCADE")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LoginAttempt(Base):
    __tablename__ = "login_attempts"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), index=True)
    created_at: Mapped[datetime] = created()


class UserClientAccess(Base):
    __tablename__ = "user_client_access"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    client_id: Mapped[str] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), primary_key=True)


# ---------- Organisation ----------

class Department(Base):
    __tablename__ = "departments"
    id: Mapped[str] = pk()
    code: Mapped[str] = mapped_column(String(10), unique=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    mission: Mapped[str] = mapped_column(Text, default="")
    head_employee_id: Mapped[str | None] = mapped_column(
        ForeignKey("employees.id", use_alter=True, name="department_head_fk", ondelete="SET NULL"))
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class ModelProfile(Base):
    """A reusable model configuration. Agents point at one; they never own a model."""
    __tablename__ = "model_profiles"
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(80), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")
    provider: Mapped[str] = mapped_column(String(30))
    model: Mapped[str] = mapped_column(String(120), default="")
    max_output_tokens: Mapped[int] = mapped_column(Integer, default=4000)
    # USD per million tokens. Null means "price not entered", and cost is shown as unknown.
    input_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    output_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    # Tried once, straight away, when this setup's provider fails.
    fallback_id: Mapped[str | None] = mapped_column(
        ForeignKey("model_profiles.id", name="model_fallback_fk", ondelete="SET NULL"))
    fallback: Mapped["ModelProfile | None"] = relationship(remote_side=[id])
    __table_args__ = (CheckConstraint("fallback_id IS NULL OR fallback_id <> id", name="not_own_fallback"),)


class Employee(Base):
    __tablename__ = "employees"
    id: Mapped[str] = pk()
    code: Mapped[str] = mapped_column(String(12), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    title: Mapped[str] = mapped_column(String(160), unique=True)
    kind: Mapped[str] = mapped_column(String(10), default="ai_agent")
    department_id: Mapped[str | None] = fk("departments.id")
    subdepartment: Mapped[str] = mapped_column(String(120), default="")
    manager_id: Mapped[str | None] = fk("employees.id")
    seniority: Mapped[str] = mapped_column(String(20), default="specialist")
    job_description: Mapped[str] = mapped_column(Text, default="")
    responsibilities: Mapped[list] = mapped_column(JSONB, default=list)
    skills: Mapped[list] = mapped_column(JSONB, default=list)
    tools: Mapped[list] = mapped_column(JSONB, default=list)
    system_prompt: Mapped[str] = mapped_column(Text, default="")
    input_schema: Mapped[dict] = mapped_column(JSONB, default=dict)
    output_schema: Mapped[dict] = mapped_column(JSONB, default=dict)
    model_profile_id: Mapped[str | None] = fk("model_profiles.id")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    can_delegate: Mapped[bool] = mapped_column(Boolean, default=False)
    # When true, every result this agent produces waits for a person.
    always_review: Mapped[bool] = mapped_column(Boolean, default=False)
    max_concurrent: Mapped[int] = mapped_column(Integer, default=1)
    monthly_token_limit: Mapped[int] = mapped_column(BigInteger, default=500_000)
    created_at: Mapped[datetime] = created()

    department: Mapped[Department | None] = relationship(foreign_keys=[department_id])
    manager: Mapped["Employee | None"] = relationship(remote_side=[id])
    model_profile: Mapped[ModelProfile | None] = relationship()

    __table_args__ = (
        one_of("kind", "human", "ai_agent", name="employee_kind"),
        one_of("seniority", "founder", "executive", "head", "manager", "specialist", name="employee_seniority"),
        CheckConstraint("manager_id IS NULL OR manager_id <> id", name="not_own_manager"),
        CheckConstraint("max_concurrent BETWEEN 1 AND 20", name="concurrency_range"),
    )


class AgentTemplate(Base):
    __tablename__ = "agent_templates"
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(120), unique=True)
    config: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = created()


class DepartmentLink(Base):
    """A department whose head this agent may delegate to, beyond its own direct reports."""
    __tablename__ = "employee_department_access"
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), primary_key=True)
    department_id: Mapped[str] = mapped_column(ForeignKey("departments.id", ondelete="CASCADE"), primary_key=True)


# ---------- Clients ----------

class Client(Base):
    __tablename__ = "clients"
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(160), unique=True)
    industry: Mapped[str] = mapped_column(String(120), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = created()


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[str] = pk()
    client_id: Mapped[str] = fk("clients.id", nullable=False)
    name: Mapped[str] = mapped_column(String(160))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = created()
    __table_args__ = (UniqueConstraint("id", "client_id", name="project_client_pair"),)


class AgentClientAccess(Base):
    __tablename__ = "agent_client_access"
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), primary_key=True)
    client_id: Mapped[str] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), primary_key=True)


# ---------- Work ----------

TASK_STATUSES = ("blocked", "awaiting_start", "queued", "running", "waiting_on_subtasks",
                 "awaiting_review", "completed", "failed", "cancelled")


class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[str] = pk()
    number: Mapped[int] = mapped_column(
        Integer, server_default=text("nextval('task_number_seq')"), unique=True)
    parent_id: Mapped[str | None] = fk("tasks.id")
    assignee_id: Mapped[str] = fk("employees.id", nullable=False)
    reporting_manager_id: Mapped[str | None] = fk("employees.id")
    client_id: Mapped[str | None] = fk("clients.id")
    project_id: Mapped[str | None] = mapped_column(String(36))
    objective: Mapped[str] = mapped_column(String(300))
    instructions: Mapped[str] = mapped_column(Text, default="")
    input_data: Mapped[dict] = mapped_column(JSONB, default=dict)
    expected_output: Mapped[str] = mapped_column(Text, default="")
    priority: Mapped[int] = mapped_column(Integer, default=2)  # 1 urgent, 2 normal, 3 low
    deadline: Mapped[datetime | None] = ts()
    status: Mapped[str] = mapped_column(String(24), index=True)
    approval: Mapped[str] = mapped_column(String(20), default="none")
    result: Mapped[dict | None] = mapped_column(JSONB)
    evidence: Mapped[list] = mapped_column(JSONB, default=list)
    quality_score: Mapped[int | None] = mapped_column(Integer)
    feedback: Mapped[str] = mapped_column(Text, default="")
    rework_count: Mapped[int] = mapped_column(Integer, default=0)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    depth: Mapped[int] = mapped_column(Integer, default=0)
    # Why a queued task is not moving (no model, paused, budget). Null when it can run.
    hold_reason: Mapped[str | None] = mapped_column(String(300))
    run_after: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    lease_token: Mapped[str | None] = mapped_column(String(36))
    lease_expires_at: Mapped[datetime | None] = ts()
    created_by: Mapped[str | None] = fk("users.id")
    created_at: Mapped[datetime] = created()
    completed_at: Mapped[datetime | None] = ts()

    assignee: Mapped[Employee] = relationship(foreign_keys=[assignee_id])
    client: Mapped[Client | None] = relationship(foreign_keys=[client_id])

    __table_args__ = (
        one_of("status", *TASK_STATUSES, name="task_status"),
        one_of("approval", "none", "before_start", "before_finish", name="task_approval"),
        CheckConstraint("priority BETWEEN 1 AND 3", name="task_priority"),
        CheckConstraint("quality_score BETWEEN 0 AND 100", name="task_quality"),
        CheckConstraint("project_id IS NULL OR client_id IS NOT NULL", name="project_needs_client"),
        # A task can never pair one client with another client's project.
        ForeignKeyConstraint(["project_id", "client_id"], ["projects.id", "projects.client_id"],
                             name="task_project_client_fk"),
        Index("task_queue", "status", "priority", "run_after"),
    )


class TaskDependency(Base):
    __tablename__ = "task_dependencies"
    task_id: Mapped[str] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True)
    depends_on_id: Mapped[str] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True)
    __table_args__ = (CheckConstraint("task_id <> depends_on_id", name="no_self_dependency"),)


class Run(Base):
    """One attempt by one agent. Never overwritten: this is the execution history."""
    __tablename__ = "runs"
    id: Mapped[str] = pk()
    task_id: Mapped[str] = fk("tasks.id", nullable=False)
    employee_id: Mapped[str] = fk("employees.id", nullable=False)
    status: Mapped[str] = mapped_column(String(12))
    provider: Mapped[str] = mapped_column(String(30))
    model: Mapped[str] = mapped_column(String(120))
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    error: Mapped[str] = mapped_column(Text, default="")
    output_text: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    finished_at: Mapped[datetime | None] = ts()
    __table_args__ = (one_of("status", "running", "succeeded", "failed", name="run_status"),)


class Escalation(Base):
    __tablename__ = "escalations"
    id: Mapped[str] = pk()
    task_id: Mapped[str] = fk("tasks.id", nullable=False)
    raised_to_id: Mapped[str | None] = fk("employees.id")
    reason: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = created()
    resolved_at: Mapped[datetime | None] = ts()


class AuditEvent(Base):
    """Append-only. A database trigger rejects updates and deletes."""
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    created_at: Mapped[datetime] = created()
    actor_type: Mapped[str] = mapped_column(String(10))  # user, agent, system
    actor_id: Mapped[str | None] = mapped_column(String(36))
    actor_name: Mapped[str] = mapped_column(String(160))
    action: Mapped[str] = mapped_column(String(60), index=True)
    entity_type: Mapped[str] = mapped_column(String(30))
    entity_id: Mapped[str] = mapped_column(String(36), index=True)
    detail: Mapped[dict] = mapped_column(JSONB, default=dict)


class CompanySettings(Base):
    __tablename__ = "company_settings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    name: Mapped[str] = mapped_column(String(120), default="Agency OS")
    paused: Mapped[bool] = mapped_column(Boolean, default=False)
    monthly_token_limit: Mapped[int] = mapped_column(BigInteger, default=5_000_000)
    __table_args__ = (CheckConstraint("id = 1", name="single_row"),)

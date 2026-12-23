"""Performance numbers, always computed from tasks and runs. Nothing here is stored or typed in."""
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from .models import Employee, Run, Task

MIN_RATED = 3


def _count(condition):
    return func.count(case((condition, 1)))


def performance(db: Session, employee_filter) -> dict[str, dict]:
    """Keyed by employee id. Employees with no work are absent."""
    tasks = db.execute(select(
        Task.assignee_id,
        func.count().label("assigned"),
        _count(Task.status == "completed").label("completed"),
        _count(Task.status == "failed").label("failed"),
        _count(Task.status == "running").label("running"),
        _count(Task.status.not_in(("completed", "failed", "cancelled"))).label("open"),
        _count(Task.rework_count > 0).label("reworked"),
        _count((Task.status == "completed") & Task.quality_score.is_not(None)).label("rated"),
        func.avg(Task.quality_score).filter(Task.status == "completed").label("quality"),
    ).join(Employee, Employee.id == Task.assignee_id).where(employee_filter).group_by(Task.assignee_id)).mappings()
    result = {row["assignee_id"]: dict(row) for row in tasks}
    runs = db.execute(select(
        Run.employee_id, func.count().label("runs"),
        _count(Run.status == "failed").label("failed_runs"),
        func.sum(Run.input_tokens + Run.output_tokens).label("tokens"),
        func.sum(Run.cost_usd).label("cost_usd"),
        _count(Run.cost_usd.is_(None) & (Run.input_tokens > 0)).label("unpriced_runs"),
        func.avg(func.extract("epoch", Run.finished_at - Run.started_at)).label("avg_seconds"),
        func.max(Run.started_at).label("last_run"),
    ).join(Employee, Employee.id == Run.employee_id).where(employee_filter).group_by(Run.employee_id)).mappings()
    for row in runs:
        result.setdefault(row["employee_id"], {}).update(row)
    for row in result.values():
        row.pop("assignee_id", None)
        row.pop("employee_id", None)
        finished = row.get("completed", 0) + row.get("failed", 0)
        row["success_rate"] = row["completed"] / finished if finished else None
        row["rework_rate"] = row["reworked"] / finished if finished else None
        for key in ("quality", "cost_usd", "avg_seconds"):
            row[key] = float(row[key]) if row.get(key) is not None else None
        row["score"] = score(row)
    return result


def score(row: dict) -> int | None:
    """Half reviewer quality, 30% success, 20% right first time. Volume never counts, and there is
    no score until a person has rated at least three results."""
    if row.get("rated", 0) < MIN_RATED:
        return None
    first_time = 1 - min(row["rework_rate"], 1)
    return round(0.5 * row["quality"] + 30 * row["success_rate"] + 20 * first_time)

"""Creates the starting organisation. Safe to run again: it does nothing if one exists."""
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .audit import record
from .engine import company
from .models import Department, DepartmentLink, Employee, ModelProfile
from .org_chart import DEPARTMENTS, NAMES, PEOPLE

SKILLS = {
    None: ["Prioritisation", "Cross-team coordination", "Executive reporting"],
    "D01": ["System design", "Technical writing", "Risk assessment"],
    "D02": ["Release planning", "Specification review", "Quality assurance"],
    "D03": ["Product discovery", "Specification writing", "Evidence-based prioritisation"],
    "D04": ["Pipeline management", "Discovery", "Commercial writing"],
    "D05": ["Company research", "Lead scoring", "Source checking"],
    "D06": ["Personalised writing", "Spam Act awareness", "Reply classification"],
    "D07": ["Brand voice", "Campaign planning", "Performance analysis"],
    "D08": ["Experiment design", "Funnel analysis", "Statistical reasoning"],
    "D09": ["Account planning", "Client writing", "Risk spotting"],
    "D10": ["Financial analysis", "Process documentation", "Record keeping"],
}
# Work that would go to a client, a prospect or a bank always waits for a person.
REVIEW_TITLES = {"Proposal Writer", "Client Communications Writer", "Customer Support Agent", "Invoicing Assistant",
                 "Payment Monitoring Assistant", "Client Reporting Analyst"}


def seed(db: Session, founder_name: str = "Founder") -> bool:
    if db.scalar(select(Employee.id).limit(1)):
        return False
    company(db)
    lead = ModelProfile(name="Leadership", provider="openai",
                        description="For executives and managers who plan, delegate and combine work.")
    work = ModelProfile(name="Specialist", provider="openai",
                        description="For specialists who do one well-defined job.")
    db.add_all([lead, work])
    departments = {code: Department(code=code, name=name, mission=mission) for code, name, _, mission in DEPARTMENTS}
    db.add_all(departments.values())
    db.flush()
    head_of = {title: code for code, _, title, _ in reversed(DEPARTMENTS)}
    founder = Employee(code="FOUNDER", name=founder_name, title="Founder and CEO", kind="human", seniority="founder",
                       job_description="Final authority over the company.")
    db.add(founder)
    db.flush()
    by_title = {founder.title: founder}
    home: dict[str, str | None] = {}
    for name, (title, boss, sub, level, duties) in zip(NAMES, PEOPLE, strict=True):
        code = home[title] = head_of.get(title, home.get(boss))
        # Product managers report to the Product Engineering Manager but run their own department.
        if title.endswith("Product Manager"):
            code = home[title] = "D03"
        manages = level != "specialist"
        duty_list = duties.split("; ")
        number = db.scalar(text("SELECT nextval('employee_code_seq')"))
        person = Employee(
            code=f"AGT-{number:04d}", name=name, title=title, manager_id=by_title[boss].id, seniority=level,
            department_id=departments[code].id if code else None, subdepartment=sub,
            job_description=f"{duty_list[0]}.", responsibilities=duty_list, skills=SKILLS[code],
            system_prompt=(
                "You work for an Australian agency that provides AI, automation and marketing services to small, "
                "medium and enterprise businesses. Use Australian English. Be specific, concise and honest about "
                "uncertainty. " + (
                    "As a manager, delegate only when splitting the work makes the result better, and check your "
                    "team's results against the objective before combining them." if manages else
                    "Do your own job well and stay within it. Say so if a request belongs to someone else.")),
            model_profile_id=(lead if manages else work).id, can_delegate=manages,
            always_review=title in REVIEW_TITLES or (code == "D06" and not manages),
            max_concurrent=2 if manages else 1, monthly_token_limit=500_000 if manages else 250_000)
        db.add(person)
        db.flush()
        by_title[title] = person
    for code, _, head, _ in DEPARTMENTS:
        departments[code].head_employee_id = by_title[head].id
    coo = by_title["Chief Operating Officer"]
    db.add_all(DepartmentLink(employee_id=coo.id, department_id=d.id) for d in departments.values())
    db.flush()
    record(db, None, "organisation.created", founder, agents=len(PEOPLE), departments=len(departments))
    return True

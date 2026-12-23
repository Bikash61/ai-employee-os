from typing import Annotated, Any, Literal

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
from pydantic import AwareDatetime, BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

Line = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Long = Annotated[str, StringConstraints(strip_whitespace=True, max_length=20_000)]
Items = Annotated[list[Line], Field(max_length=50)]
Seniority = Literal["executive", "head", "manager", "specialist"]


class In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SignIn(In):
    email: EmailStr
    password: str = Field(max_length=200)


class DepartmentIn(In):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    mission: Long = ""
    head_employee_id: str | None = None
    active: bool = True


class EmployeeIn(In):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    title: Line
    department_id: str | None = None
    subdepartment: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] = ""
    manager_id: str
    seniority: Seniority = "specialist"
    job_description: Long = ""
    responsibilities: Items = []
    skills: Items = []
    system_prompt: Long = ""
    input_schema: dict[str, Any] = {}
    output_schema: dict[str, Any] = {}
    model_profile_id: str | None = None
    active: bool = True
    can_delegate: bool = False
    always_review: bool = False
    max_concurrent: int = Field(1, ge=1, le=20)
    monthly_token_limit: int = Field(500_000, ge=0, le=10**12)
    delegate_department_ids: list[str] = []

    @field_validator("input_schema", "output_schema")
    @classmethod
    def valid_schema(cls, value: dict) -> dict:
        try:
            Draft202012Validator.check_schema(value)
        except SchemaError as exc:
            raise ValueError(f"not a valid JSON Schema: {exc.message}") from exc
        return value


class TemplateIn(In):
    name: Line
    employee_id: str


class TaskIn(In):
    assignee_id: str
    objective: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)]
    instructions: Long = ""
    expected_output: Long = ""
    input_data: dict[str, Any] = {}
    priority: int = Field(2, ge=1, le=3)
    deadline: AwareDatetime | None = None
    approval: Literal["none", "before_start", "before_finish"] = "before_finish"
    client_id: str | None = None
    project_id: str | None = None
    depends_on: list[str] = Field([], max_length=20)


class ApproveIn(In):
    quality_score: int | None = Field(None, ge=0, le=100)


class ChangesIn(In):
    feedback: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=5000)]


class ReassignIn(In):
    assignee_id: str


class ClientIn(In):
    name: Line
    industry: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] = ""
    active: bool = True


class ProjectIn(In):
    name: Line


class AccessIn(In):
    employee_ids: list[str] = Field(max_length=2000)


class ModelProfileIn(In):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    description: Long = ""
    provider: Literal["openai", "anthropic"]
    model: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] = ""
    max_output_tokens: int = Field(4000, ge=256, le=64_000)
    input_price: float | None = Field(None, ge=0, le=10_000)
    output_price: float | None = Field(None, ge=0, le=10_000)
    fallback_id: str | None = None


class CompanyIn(In):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    monthly_token_limit: int = Field(ge=0, le=10**13)


class PauseIn(In):
    paused: bool


class UserIn(In):
    email: EmailStr
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    password: str = Field(min_length=12, max_length=200)
    role: Literal["founder", "manager", "viewer"]
    department_id: str | None = None
    client_ids: list[str] = []


class ActiveIn(In):
    active: bool



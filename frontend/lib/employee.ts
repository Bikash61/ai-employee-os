import type { Employee, EmployeeBody } from "./types";

const KEYS = ["name", "title", "department_id", "subdepartment", "manager_id", "seniority", "job_description", "responsibilities",
  "skills", "system_prompt", "input_schema", "output_schema", "model_profile_id", "active", "can_delegate", "always_review",
  "max_concurrent", "monthly_token_limit", "delegate_department_ids"] as const;

/** The editable part of an employee, as the API expects it back. */
export function toBody(e: Employee): EmployeeBody {
  return Object.fromEntries(KEYS.map((k) => [k, e[k]])) as unknown as EmployeeBody;
}

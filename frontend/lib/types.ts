export type Status = "blocked" | "awaiting_start" | "queued" | "running" | "waiting_on_subtasks" | "awaiting_review"
  | "completed" | "failed" | "cancelled";

export type Me = { name: string; email: string; role: "founder" | "manager" | "viewer"; company: string; paused: boolean };

export type Stats = {
  assigned?: number; completed?: number; failed?: number; running?: number; open?: number; rated?: number;
  quality: number | null; success_rate: number | null; rework_rate: number | null; score: number | null;
  runs?: number; failed_runs?: number; tokens?: number; cost_usd: number | null; unpriced_runs?: number;
  avg_seconds: number | null; last_run?: string;
};

export type Person = {
  id: string; code: string; name: string; title: string; kind: "human" | "ai_agent"; active: boolean;
  seniority: string; department_id: string | null; subdepartment: string; manager_id: string | null; stats?: Stats | null;
};

export type EmployeeBody = {
  name: string; title: string; department_id: string | null; subdepartment: string; manager_id: string;
  seniority: string; job_description: string; responsibilities: string[]; skills: string[]; system_prompt: string;
  input_schema: object; output_schema: object; model_profile_id: string | null; active: boolean; can_delegate: boolean;
  always_review: boolean; max_concurrent: number; monthly_token_limit: number; delegate_department_ids: string[];
};

export type RunRow = {
  id: string; status: string; model: string; error: string; cost_usd: string | null; started_at: string; finished_at: string | null;
};

export type Employee = Omit<Person, "stats"> & EmployeeBody & {
  department: string | null; manager: Person | null; model_profile: string | null; reports: Person[]; stats: Stats | null;
  tasks: { id: string; number: number; objective: string; status: Status }[];
  runs: (RunRow & { task_id: string; task_number: number; objective: string; tokens: number })[];
};

export type Department = {
  id: string; code: string; name: string; mission: string; active: boolean; head: Person | null;
  active_agents: number; open_tasks: number;
};

export type TaskRow = {
  id: string; number: number; objective: string; status: Status; priority: number; deadline: string | null; overdue: boolean;
  hold_reason: string | null; assignee: { id: string; code: string; name: string; title: string }; client: string | null; created_at: string;
};

export type Task = TaskRow & {
  instructions: string; input_data: object; expected_output: string; approval: string;
  result: { summary: string; output: unknown } | null; evidence: string[]; quality_score: number | null; feedback: string;
  rework_count: number; client_id: string | null; project: string | null; completed_at: string | null; reporting_manager: string | null;
  escalation: string | null; parent: TaskRow | null; subtasks: TaskRow[]; depends_on: TaskRow[];
  runs: (RunRow & { provider: string; input_tokens: number; output_tokens: number })[];
  events: { id: number; at: string; actor: string; action: string; detail: Record<string, unknown> }[];
};

export type Client = { id: string; name: string; industry: string; active: boolean; projects: { id: string; name: string }[]; agent_ids: string[] };

export type ModelProfile = {
  id: string; name: string; description: string; provider: string; model: string; max_output_tokens: number;
  input_price: number | null; output_price: number | null; fallback_id: string | null; agents: number;
};

export type SettingsData = {
  company: { name: string; paused: boolean; monthly_token_limit: number; tokens_this_month: number };
  providers: Record<string, boolean>; models: ModelProfile[];
  users: { id: string; name: string; email: string; role: string; active: boolean; department_id: string | null; client_ids: string[] }[];
};

export type Overview = {
  agents: { total: number; active: number; inactive: number; working: number };
  tasks: Partial<Record<Status, number>>; needs_you: TaskRow[]; needs_you_total: number;
  held: { reason: string; count: number }[]; recent: TaskRow[];
  month: { failed_runs: number; tokens: number; cost_usd: string | null; unpriced_runs: number; token_limit: number | null };
  departments: { id: string; code: string; name: string; waiting: number; running: number; review: number; failed: number; completed: number }[];
  clients: number; projects: number;
};

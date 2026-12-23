# Architecture

## How it fits together

```
Browser -> Next.js (web) -> FastAPI (api) -> PostgreSQL <- workers -> OpenAI or Anthropic
```

| Part | Job |
| --- | --- |
| `frontend/` | Screens. Holds no business rules and never sees an API key. |
| `backend/app/routers/` | The API: checks who is asking, then calls the engine. |
| `backend/app/engine.py` | Every rule about tasks: who may delegate, budgets, approvals, retries. |
| `backend/app/worker.py` | Takes tasks from the queue and runs them. Add more processes for more throughput. |
| `backend/app/providers.py` | One small function per model provider. |
| `backend/app/org_chart.py` | The starting 200 positions. Used once; the database is the truth afterwards. |

An AI employee is a database record: a position, instructions, permissions and limits. It points to a shared model setup.
There is no running process per employee, so 2,000 cost the same to hold as 200.

## How a task runs

1. A person, or a manager agent, creates a task. It is `blocked` if it depends on others, `awaiting_start` if it needs
   approval first, otherwise `queued`.
2. A worker takes it, unless something holds it: company paused, agent inactive, client access removed, no model, token
   limit reached, or the agent is busy. The reason is shown on the task.
3. The model replies with JSON. If the provider fails, the backup model setup is tried straight away as a separate run. It is either finished work or a list of subtasks for the agent's own team.
4. The engine checks the reply. Invalid work is sent back with the reason. Three failed attempts escalate to the manager
   on record and appear in the founder's "Waiting on you" list.
5. Finished work completes or waits for review. When all subtasks finish, the manager gets the results to combine.

If a worker dies, its claim on the task expires after five minutes and the task is retried. A late reply is discarded.

## Where the brief conflicted, and what was chosen

| Brief | Choice |
| --- | --- |
| Ten departments report to the COO, but the Technical Officer reports to the founder, and Product, Research and Outreach report to other heads | Followed the specific reporting lines. The COO can hand work to all ten heads. |
| "Niche Product Engineering" is a department with no head, and its products report to the Product Engineering Manager | That manager heads both departments 02 and 03. |
| Redis and Celery, or an equivalent | The queue is in PostgreSQL. A task and its queue entry then change together, so none can be lost between two systems. Revisit if load testing in phase 7 shows it is a limit. |
| LangGraph | Not used yet. Today's flow is one model call plus rules that belong in the database. It earns its place in phase 6, when agents take many tool steps within one task. |
| pgvector, object storage, Langfuse, OpenTelemetry | Added with the features that need them: knowledge base, files and monitoring. |
| Docker | Optional. On Windows the app runs directly on the installed PostgreSQL, Python and Node.js, which saves several gigabytes. `docker-compose.yml` is there for servers. |
| Separate `agent-engine`, `database`, `integrations`, `infrastructure` and `tests` folders | Kept inside `backend/`, because the engine, tables and tests change together. Integrations get a folder when the first one is built. |
| Show revenue, pipeline and profitability on the dashboard | Left off until the modules that produce those numbers exist, because the brief also bans placeholder figures. |

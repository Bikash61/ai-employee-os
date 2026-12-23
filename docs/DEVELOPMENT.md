# Development

Open this folder in VS Code. Run `Setup.cmd` once first.

| Change | Then |
| --- | --- |
| Backend code | Run `Start.cmd` again |
| Website code | In `frontend`, run `npm run build`, then `Start.cmd`. For live reload, stop Agency OS, start the API yourself and run `npm run dev` with `API_URL=http://127.0.0.1:8010` |
| Database tables | Edit `backend/app/models.py`. In `backend`, run `.venv\Scripts\python -m alembic revision --autogenerate -m "what changed"`, read the result, then `.venv\Scripts\python -m alembic upgrade head` |
| API, tables or starting organisation | In `backend`, run `.venv\Scripts\python ..\scripts\generate_docs.py` |

## Rules worth keeping

- Rules about what agents may do belong in `backend/app/engine.py`, never in a prompt alone.
- Everything a signed-in person reads goes through `Scope` in `security.py`, so departments and clients stay separate.
- Code that changes task state calls `lock_graph` first.
- Changes that matter call `audit.record` in the same transaction.
- No screen shows a number that is not calculated from the database.

## Tests

`Run-Tests.cmd` uses the separate `agency_os_test` database and never touches your data. No test calls a paid model.

## Add a model provider

Write one function in `backend/app/providers.py`, register it in `PROVIDERS`, add its key and address to `config.py`, its list address to
`list_models`, and its name to `schemas.py` and the settings page.

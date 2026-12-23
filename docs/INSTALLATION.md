# Installation on Windows

You need PostgreSQL 16 or 17, Python 3.11 or newer, Node.js 20.9 or newer, and 3 GB free. Docker is not needed.

1. Double-click `Setup.cmd`. It asks for:
   - the password of the PostgreSQL user `postgres`, chosen when PostgreSQL was installed
   - your AI provider and API key (you can skip this)
   - your name, email and a new password for signing in to Agency OS
2. It then installs everything inside this folder, which takes several minutes, and opens http://localhost:3000.
3. In **Settings > Model setups**, edit *Leadership* and *Specialist* and choose a model for each. Add prices to see costs.

Setup only adds a database user `agency_os` and the databases `agency_os` and `agency_os_test`. It is safe to run again.

## Every day

| To | Run |
| --- | --- |
| Start | `Start.cmd` |
| Stop | `Stop.cmd` |
| Add or change an API key | `Add-Key.cmd` |

Agents only work while Agency OS is running and the computer is awake.

## If something goes wrong

- **"PostgreSQL is installed but not running":** open Services and start the one whose name begins with `postgresql`.
- **"Another program is using port 3000":** close the other program, often another development server.
- **It will not start:** the logs are in the `.run` folder.
- **Forgotten Agency OS password:** in a terminal in `backend`, run `.venv\Scripts\python -m app.cli reset-password`.

## Back up

In a terminal in this folder. It asks for the database password, which is in `backend\.env`:

```
"C:\Program Files\PostgreSQL\17\bin\pg_dump" -h 127.0.0.1 -U agency_os -Fc -f agency.dump agency_os
```

## On a server, with Docker

Copy `.env.example` to `.env`, fill it in, then run `docker compose up -d --build` and `docker compose exec api python -m app.cli setup`.
Keep it behind HTTPS and set `COOKIE_SECURE=true`.

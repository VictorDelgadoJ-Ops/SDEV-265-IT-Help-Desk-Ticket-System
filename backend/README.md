# Flask backend

The backend connects to the local PostgreSQL database. The React frontend should call Flask API routes; it should never connect directly to PostgreSQL.

## Run locally on Windows

Start PostgreSQL using the Docker instructions in [the database guide](../database/README.md). From a VS Code terminal at the repository root, create a Python environment, install the backend dependencies, and start Flask:

```powershell
py -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
backend\.venv\Scripts\python.exe backend\run.py
```

The Flask app loads database settings from the root `.env` file. The default host, port, database, and username match the Docker Compose setup; set `HELPDESK_DB_PASSWORD` in `.env` to the same value used by the PostgreSQL container. Set `FLASK_SECRET_KEY` to a long, random value so sessions remain valid across restarts. Generate one with `py -c "import secrets; print(secrets.token_hex(32))"`. The `.env` file is ignored by Git.

The app exposes:

- `GET /api/health` — checks that Flask is running.
- `GET /api/health/database` — runs `SELECT 1` and reports whether Flask can connect to PostgreSQL.
- `POST /api/auth/register` — creates a User or Technician account and signs it in.
- `POST /api/auth/login` and `POST /api/auth/logout` — start or end a session.
- `GET /api/auth/me` — returns the signed-in account.
- `GET /api/tickets` — returns the signed-in user's requests, a technician's available/assigned queue, or all manager tickets.
- `GET /api/tickets/options` — returns ticket categories and statuses; managers also receive active technicians.
- `POST /api/tickets` — lets a User submit a request.
- `POST /api/tickets/<id>/claim` — lets a Technician claim an unassigned request.
- `PATCH /api/tickets/<id>` — lets assigned Technicians update status and Managers update status or assignment.
- `GET /api/maintenance/runs` — lets a Manager view recent GitHub Actions validation and dependency-check results.

Create the one manager account separately (public registration cannot create managers). Run `backend\.venv\Scripts\python.exe -m flask --app backend.run create-manager` from the repository root and follow the prompts. The command refuses to create another manager.

Run the backend tests without needing a running database:

```powershell
backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -t .
```

Database-backed routes should use parameterized SQL and continue to enforce role permissions in Flask. Ticket history is recorded by the database trigger when support staff update a ticket.

The [maintenance workflow](../.github/workflows/maintenance.yml) runs on pushes, pull requests, manual dispatch, and daily at 09:00 UTC. It runs backend tests, frontend login validation tests, and the frontend production build, then reports outdated Python and JavaScript packages in the workflow summary. Outdated packages fail their check so they are visible as items needing attention.

The manager dashboard reads the latest workflow results from the private repository. Create a fine-grained GitHub token limited to this repository with **Actions: read-only** permission. Set `GITHUB_MAINTENANCE_TOKEN` in the root `.env` file and keep it out of source control. `GITHUB_MAINTENANCE_REPOSITORY` can override the default `owner/repository` value. Restart Flask after changing `.env`. The token is used only by Flask and is never sent to the browser.

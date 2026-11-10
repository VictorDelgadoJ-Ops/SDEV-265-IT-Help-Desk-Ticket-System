# Flask backend

The backend connects to the local PostgreSQL database. The React frontend should call Flask API routes; it should never connect directly to PostgreSQL.

## Run locally on Windows

Start PostgreSQL using the Docker instructions in [the database guide](../database/README.md). From a VS Code terminal at the repository root, create a Python environment, install the backend dependencies, and start Flask:

```powershell
py -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
backend\.venv\Scripts\python.exe backend\run.py
```

The Flask app loads database settings from the root `.env` file. The default host, port, database, and username match the Docker Compose setup; set `HELPDESK_DB_PASSWORD` in `.env` to the same value used by the PostgreSQL container. The `.env` file is ignored by Git.

The app exposes:

- `GET /api/health` — checks that Flask is running.
- `GET /api/health/database` — runs `SELECT 1` and reports whether Flask can connect to PostgreSQL.

Run the backend tests without needing a running database:

```powershell
backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -t .
```

Database-backed routes should use parameterized SQL and continue to enforce role permissions in Flask.

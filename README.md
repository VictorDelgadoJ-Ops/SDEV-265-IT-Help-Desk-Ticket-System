# SDEV-265 IT Help Desk Ticket System

This repository contains our SDEV-265 college group project: an IT Help Desk Ticket System for submitting and tracking IT support requests. It uses a React frontend, a Python Flask API, and PostgreSQL for local development.

The browser communicates with PostgreSQL through the Flask API; it does not connect to the database directly. This guide covers local setup, startup, health checks, tests, and shutdown. See [database/README.md](database/README.md), [backend/README.md](backend/README.md), and [frontend/README.md](frontend/README.md) for component details. Project changes are summarized in [COMMIT_LOG.md](COMMIT_LOG.md).

## View and Use Application via Heroku

Our application is deployed on Heroku and can be used in the browser with no local setup:

- [Click here to access](https://sdev-265-it-help-desk-ticket-68ee6fa1f83e.herokuapp.com/)

### Getting Started

1. Open the link above.
2. Select **Sign Up** to create a new account as a **User** or a **Technician**. (there are already a few existing user and tech accounts)
3. Log in with your new account.

Alternatively, for testing purposes you can login with a already existing test user or technician account

| Role | Email | Password |
|------|-------|----------|
| **Manager** | `manageremail@email.com` | `password123` |
| **Technician** | `tech1@test.com` | `techtest` |
| **User** | `user@test.com` | `usertest` |

### Manager Test Account

Manager accounts can't be created through the sign-up page. They are set up by an
administrator directly in the database. To let reviewers test manager features,
the team created this demo account:

| Field | Value |
|-------|-------|
| **Email** | `manageremail@email.com` |
| **Password** | `password123` |

> Warning: All existing account info is provided for demonstration and grading purposes only.

## Run locally on Windows

### Requirements

- Windows 10 or later, with this repository opened in PowerShell or VS Code.
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) running with its Linux container engine.
- Python 3 and the Python launcher (`py`).
- Node.js and npm.

### First-time setup

1. In the repository root, create the local environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

   Edit `.env` and replace `POSTGRES_ADMIN_PASSWORD` and `HELPDESK_DB_PASSWORD` with local passwords. Keep `.env` private; it is ignored by Git. Optionally replace `FLASK_SECRET_KEY` with a stable random value:

   ```powershell
   py -c "import secrets; print(secrets.token_hex(32))"
   ```

2. Create the backend virtual environment and install its dependencies:

   ```powershell
   py -m venv backend\.venv
   backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   ```

3. Install frontend dependencies:

   ```powershell
   Set-Location frontend
   npm.cmd install
   Set-Location ..
   ```

### Start the application

Start Docker Desktop and wait for it to finish starting. Then, from the repository root, start the app:

```powershell
.\start-help-desk.ps1
```

The script starts PostgreSQL with Docker Compose, launches the Flask API and Vite frontend if they are not already running, waits for the health endpoints, and opens the website. If PowerShell blocks the script:

```powershell
powershell -ExecutionPolicy Bypass -File .\start-help-desk.ps1
```

Open [http://localhost:5173](http://localhost:5173) if it does not open automatically. Register a User or Technician account from the home page. To create the one Manager account, run this once from the repository root and follow the prompts:

```powershell
backend\.venv\Scripts\python.exe -m flask --app backend.run create-manager
```

### Check application health

The home page includes an **Infrastructure health** panel. It checks the Flask API and PostgreSQL, shows response times and recent checks, and refreshes automatically. Select **Run checks** to refresh it manually. A healthy local setup displays **2/2 services online**, with both services marked **Connected**.

You can also check each service from PowerShell:

```powershell
Invoke-RestMethod http://localhost:5000/api/health
Invoke-RestMethod http://localhost:5000/api/health/database
docker compose ps
docker compose exec -T db pg_isready -U postgres -d it_help_desk
```

Expected API responses are `{"status":"ok"}` and `{"status":"ok","database":"connected"}`. The database container should report `healthy`. The UI is at `http://localhost:5173`; Flask API and database health endpoints are at `http://localhost:5000/api/health` and `http://localhost:5000/api/health/database`.

If the database check returns HTTP 503, confirm Docker Desktop is running and check `docker compose ps` and `docker compose logs db`. Confirm the `HELPDESK_DB_PASSWORD` in `.env` matches the value used when the database volume was first initialized. If you change database passwords after initialization, the existing volume does not automatically recreate its database user.

### Run tests and build

Run the backend unit tests and frontend-serving tests from the repository root:

```powershell
backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -t .
backend\.venv\Scripts\python.exe -m unittest discover -s frontend\tests
```

Build the production frontend bundle:

```powershell
Set-Location frontend
npm.cmd run build
Set-Location ..
```

### Test results and screenshots

The test evidence is stored in [`test-results/`](test-results/):

- [Screenshot gallery](test-results/Screenshots/) — nine screenshots of the hosted application's pages and workflows.
- [Local health-check screenshot](test-results/live-health-check.png) — the local application with both health checks online.
- [Test summary](test-results/TEST_REPORT.md) and [raw test log](test-results/test-run.log) — automated test, build, and health-check results.

### Stop the application

Close the Flask and frontend PowerShell windows opened by the startup script to stop those processes. Stop PostgreSQL from the repository root:

```powershell
docker compose down
```

This keeps the database volume and its data for the next run. Do not add `-v` unless you intend to delete the saved local database.

## Run locally on macOS

Install Docker Desktop, Python 3, Node.js, and npm. From the repository root, create the environment file, replace the example database passwords, and install the app dependencies:

```bash
cp .env.example .env
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
npm --prefix frontend install
```

Start the application with:

```bash
bash start-help-desk.sh
```

The script starts Docker Desktop if needed, then starts PostgreSQL, Flask, and the frontend and opens the website at `http://localhost:5173`. Flask and the frontend run in the same Terminal window; press `Ctrl+C` there to stop them. Stop the database with `docker compose down`. For the health checks above, use `curl http://localhost:5000/api/health` and `curl http://localhost:5000/api/health/database`. Run the Python unit tests with `backend/.venv/bin/python -m unittest discover -s backend/tests -t .` and `backend/.venv/bin/python -m unittest discover -s frontend/tests`. Build the frontend with `npm --prefix frontend run build`.

## Heroku CI/CD

The GitHub Actions workflow in `.github/workflows/heroku.yml` deploys the repository as one Heroku container when changes to `backend/`, `frontend/`, `Dockerfile`, `.dockerignore`, or the workflow are pushed to `main`. The root `Dockerfile` builds the React frontend and packages it with the Flask API; Flask serves the built frontend and API from the same app. The workflow does not run tests.

Before deploying, add these repository secrets under **Settings → Secrets and variables → Actions**:

- `HEROKU_API_KEY`
- `HEROKU_APP_NAME`
- `HEROKU_EMAIL`

The workflow deploys with Heroku's `container` stack. Attach a Heroku Postgres add-on to the app; the app reads its `DATABASE_URL` automatically. Apply the SQL files in `database/migrations/` to the new database in filename order before using database-backed routes. Database migrations are not run automatically during deployment. Set a stable `FLASK_SECRET_KEY` in the Heroku app's config vars.

After deploying and applying the migrations, create the manager account from a terminal logged in to the Heroku CLI:

```powershell
heroku run -a YOUR_HEROKU_APP_NAME python -m flask --app backend.run create-manager
```

Follow the prompts to enter the manager's details and password. The command stores a password hash and refuses to create another manager. Do not put an account password in a SQL seed file.

For local development, run this from the repository root after setting up the backend virtual environment and database:

```powershell
backend\.venv\Scripts\python.exe -m flask --app backend.run create-manager
```

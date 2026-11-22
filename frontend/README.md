# React frontend

This is the React interface for the IT Help Desk project. The public home page explains the service. After signing in, Users can submit and track requests, Technicians can claim and update their queue, and Managers can review all tickets and assign technicians. Each workspace is backed by Flask role checks; the browser is not the security boundary.

The public page and each signed-in workspace display automatic Flask API and PostgreSQL health checks every 30 seconds, with a manual refresh, response-time history, and recent check results.

The Manager workspace also shows recent GitHub Actions maintenance runs and the pass/fail state for backend tests, frontend login validation tests, the frontend build, and Python/JavaScript dependency checks. Dependency names and version changes are available in the linked workflow summary. Configure the backend's `GITHUB_MAINTENANCE_TOKEN` as described in the [backend guide](../backend/README.md).

## Run locally on Windows

From the repository root, install the frontend dependencies once:

```powershell
cd frontend
npm.cmd install
```

In one VS Code terminal, start Docker Desktop and PostgreSQL using the [database setup guide](../database/README.md), then start Flask using the [backend guide](../backend/README.md). In a second terminal:

```powershell
cd frontend
npm.cmd run dev
```

Open the local URL printed by Vite (usually `http://localhost:5173`). Vite proxies `/api` requests to Flask at `http://127.0.0.1:5000`, so the frontend can check the API and database without a separate CORS setup.

Users and technicians can create accounts from the home page. The manager account is created separately using the command in the [backend guide](../backend/README.md); manager access is not available in public registration.

Ticket status and assignment changes are recorded in the database ticket history.

Create a production build with:

```powershell
npm.cmd run build
```

Run the frontend login validation tests from the `frontend` folder with:

```powershell
py test_authentication.py
```

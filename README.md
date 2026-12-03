# SDEV-265 IT Help Desk Ticket System

This repository contains our SDEV-265 college group project. We are developing an IT Help Desk Ticket System to help members of our college community submit and track IT support requests. The planned stack is a React frontend and a Python Flask backend, with PostgreSQL for local development.

See [database/README.md](database/README.md) for the PostgreSQL schema and local setup instructions. The frontend should communicate with the database through the Flask backend.

See [backend/README.md](backend/README.md) for running the Flask backend and checking its PostgreSQL connection. Project changes are summarized in [COMMIT_LOG.md](COMMIT_LOG.md).

See [frontend/README.md](frontend/README.md) for starting the React frontend and checking the backend/database status.

## Start the website on Windows

After Docker Desktop is running and the project has been set up, start the database, Flask API, and website with one command from the repository folder in PowerShell:

```powershell
.\start-help-desk.ps1
```

The script opens the website at `http://localhost:5173` and leaves the Flask and frontend terminal windows open so their logs are visible. If PowerShell blocks the script, run:

```powershell
powershell -ExecutionPolicy Bypass -File .\start-help-desk.ps1
```

## Start the website on macOS

After Docker Desktop is installed and the project has been set up, start the database, Flask API, and website with one command from the repository folder in Terminal:

```bash
bash start-help-desk.sh
```

The script opens Docker Desktop if it is not already running, then opens the website at `http://localhost:5173`. Flask and the frontend run in the same Terminal window instead of separate windows; press `Ctrl+C` there to stop them. To stop the database as well, run `docker compose down`.
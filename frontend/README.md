# React frontend

This is the React interface for the IT Help Desk project. The public home page explains the service. After signing in, Users can submit and track requests, Technicians can claim and update their queue, and Managers can review all tickets and assign technicians. Each workspace is backed by Flask role checks; the browser is not the security boundary.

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

Users and technicians can create accounts from the home page. Requesters choose a Low, Medium, or High priority when submitting a ticket. The manager account is created separately using the command in the [backend guide](../backend/README.md); manager access is not available in public registration.

Ticket status and assignment changes are recorded in the database ticket history.

Create a production build with:

```powershell
npm.cmd run build
```

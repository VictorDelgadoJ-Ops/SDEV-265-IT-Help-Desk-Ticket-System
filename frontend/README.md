# React frontend

This is a minimal local React interface for the IT Help Desk project. It checks the existing Flask and PostgreSQL health endpoints. Ticket creation and sign-in will need backend API routes before those features can be wired into the UI.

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

Create a production build with:

```powershell
npm.cmd run build
```

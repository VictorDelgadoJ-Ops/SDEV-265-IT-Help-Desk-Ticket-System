# Local PostgreSQL database

The database uses PostgreSQL and is designed for the Flask backend. The React frontend should make requests to Flask; it should not connect directly to PostgreSQL.

## Tables

- `users`: user, technician, and manager accounts, with a unique email address, account status, and password hash. Store a password hash, never a plaintext password.
- `ticket_categories`: categories for the ticket form; common categories are inserted by the initial migration.
- `tickets`: requester, optional technician assignee, category, description, status, priority, and timestamps.
- `ticket_comments`: messages added to a ticket.
- `ticket_history`: automatically records ticket creation and changes with the acting account and before/after values.

## Roles and ticket history

- **User:** can submit tickets and view their own requests.
- **Technician:** can view and update tickets, including resolving or closing them.
- **Manager:** can oversee tickets, assign them to technicians, and review ticket history.

Enforce these permissions in Flask on every API request; hiding buttons in React is not access control. The database role column identifies the account's role, while Flask decides which actions it may perform.

For every ticket update, Flask must set the authenticated actor's ID within the same database transaction before changing the ticket. With PostgreSQL, use `SET LOCAL app.user_id = 'the-user-id'` inside the transaction. The database trigger uses this value to associate the change with its actor and rejects updates when it is missing. Ticket creation is attributed to the requester. Restrict manager history access in Flask to managers.

When creating an account, hash the password in Flask with a password-hashing library (for example, Werkzeug's password hashing helpers) and store only the resulting value in `password_hash`. Verify login attempts against that hash; never store or log plaintext passwords.

## Run locally from VS Code with Docker

Docker Desktop is installed separately from VS Code. Start Docker Desktop and wait for its engine to finish starting, then open the repository folder in VS Code and use **Terminal > New Terminal**.

1. Copy the example environment file and edit the two passwords to values you choose for local development:

   ```powershell
   Copy-Item .env.example .env
   code .env
   ```

   `.env` is ignored by Git. Do not commit real passwords or use these local development credentials in production.

2. Start the database and wait until it reports healthy:

   ```powershell
   docker compose up -d
   docker compose ps
   ```

   The database is available on `localhost:5433`. On the first start, Docker creates the `helpdesk_app` login, runs the initial schema, and loads the default ticket categories. The database files persist in a Docker-managed volume when you stop the container.

3. Use these connection settings for Flask:

   ```text
   host: localhost
   port: 5433
   database: it_help_desk
   username: helpdesk_app
   password: the HELPDESK_DB_PASSWORD value in .env
   ```

   The Flask app should read the password from its environment, not from React or checked-in source files.

4. Stop the database without deleting its data:

   ```powershell
   docker compose down
   ```

   To remove the database and all its saved local data and start over, run `docker compose down -v`. This is destructive.

The schema initialization scripts run only when PostgreSQL creates a new, empty data volume. If you change the initial migration after the database has already been initialized, apply the change as a new migration rather than expecting the existing database to rerun it.

## Alternative: install PostgreSQL natively on Windows

1. Install PostgreSQL for Windows from [postgresql.org/download/windows](https://www.postgresql.org/download/windows/) and keep the PostgreSQL server running.
2. Open **SQL Shell (psql)** and connect as the PostgreSQL administrator (usually `postgres`). Create a local application role and database, choosing your own password:

   ```sql
   CREATE ROLE helpdesk_app LOGIN PASSWORD 'choose-a-local-password';
   CREATE DATABASE it_help_desk OWNER helpdesk_app;
   ```

3. Open PowerShell in the repository root and apply the initial schema:

   ```powershell
   psql -U helpdesk_app -d it_help_desk -f database/migrations/001_initial_schema.sql
   ```

   Enter the password you chose when prompted. If `psql` is not recognized, add PostgreSQL's `bin` folder to your PATH or run `psql.exe` using its full path.

4. To check the tables, connect with `psql -U helpdesk_app -d it_help_desk`, then run `\dt`. Type `\q` to exit.

The migration is intended to be run once when creating a fresh database. Keep local passwords out of Git. When wiring up Flask, provide its PostgreSQL connection URL through a local environment variable rather than putting credentials in source code.

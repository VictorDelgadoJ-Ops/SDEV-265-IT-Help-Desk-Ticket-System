# Local PostgreSQL database

The database uses PostgreSQL and is designed for the Flask backend. The React frontend should make requests to Flask; it should not connect directly to PostgreSQL.

## Tables

- `"Role"`: the `User`, `Technician`, and `Manager` roles.
- `"User"`: account names, unique email, role, active state, and password hash. Store a password hash, never a plaintext password.
- `"Category"` and `"Subcategory"`: ticket categories and their optional subcategories.
- `"TicketStatus"`: available ticket states.
- `"Ticket"`: requester, optional assignee, category, optional subcategory, status, priority, description, and timestamps.
- `"TicketComment"`: messages on a ticket.
- `"TicketHistory"`: automatically records ticket creation and changes, with the acting account and before/after values.

Table names use the UML's singular PascalCase names, and columns use camelCase. Because PostgreSQL folds unquoted names to lowercase, always double-quote these identifiers in SQL (for example, `SELECT * FROM "Ticket";`). The diagram's `Ticket Status` class is named `"TicketStatus"` to avoid a space in the table name.

## Roles and ticket history

- **User:** can submit tickets and view their own requests.
- **Technician:** can view and update tickets, including resolving or closing them.
- **Manager:** can oversee tickets, assign them to technicians, and review ticket history.

Ticket conversations are stored in `"TicketComment"`. Users may comment on their own requests; Technicians may comment on tickets in their queue; Managers may comment on any ticket.

Enforce these permissions in Flask on every API request; hiding buttons in React is not access control. `"User"."roleID"` references `"Role"`, and Flask decides which actions each role may perform. Public signup may select only `User` or `Technician`; manager accounts are created separately by the backend's one-time manager setup command. Validate that a ticket assignee has the `Technician` role.

For every ticket update, Flask must set the authenticated actor's ID within the same database transaction before changing the ticket. With PostgreSQL, use `SET LOCAL app.user_id = 'the-user-id'` inside the transaction. The database trigger uses this value to associate the change with its actor and rejects updates when it is missing. Ticket creation is attributed to the requester. Ticket history is available in `"TicketHistory"`; restrict history access in Flask to managers.

When creating an account, hash the password in Flask with a password-hashing library (for example, Werkzeug's password hashing helpers) and store only the resulting value in `"User"."passwordHash"`. Verify login attempts against that hash; never store or log plaintext passwords.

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

   The database is available on `localhost:5433`.    On the first start, Docker creates the `helpdesk_app` login, runs the schema migrations, and loads the default ticket categories. The database files persist in a Docker-managed volume when you stop the container.

3. Use these connection settings for Flask:

   ```text
   host: localhost
   port: 5433
   database: it_help_desk
   username: helpdesk_app
   password: the HELPDESK_DB_PASSWORD value in .env
   ```

   The Flask app should read the password from `.env`, not from React or checked-in source files. See [the backend guide](../backend/README.md) for running Flask and checking the connection.

4. Stop the database without deleting its data:

   ```powershell
   docker compose down
   ```

   To remove the database and all its saved local data and start over, run `docker compose down -v`. This is destructive.

Docker runs schema initialization only when PostgreSQL creates a new, empty data volume. For an existing local database, apply the new migration once from the repository root:

```powershell
psql -U helpdesk_app -d it_help_desk -f database/migrations/002_ticket_priority.sql
```

The migration adds ticket priority, guards completed timestamps, and indexes common reporting and filtering fields. Back up important data before applying schema changes.

To load realistic tickets for a class demo, first register at least one User and one Technician account, then run:

```powershell
psql -U helpdesk_app -d it_help_desk -f database/seeds/demo_tickets.sql
```

The seed script uses existing accounts, does not create default credentials, and skips demo tickets that already exist.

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
   psql -U helpdesk_app -d it_help_desk -f database/migrations/002_ticket_priority.sql
   ```

   Enter the password you chose when prompted. If `psql` is not recognized, add PostgreSQL's `bin` folder to your PATH or run `psql.exe` using its full path.

4. To check the tables, connect with `psql -U helpdesk_app -d it_help_desk`, then run `\dt` and `SELECT * FROM "Role";`. Type `\q` to exit.

The migration is intended to be run once when creating a fresh database. Keep local passwords out of Git. When wiring up Flask, provide its PostgreSQL connection URL through a local environment variable rather than putting credentials in source code.

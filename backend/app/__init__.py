import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
import click
import psycopg
from werkzeug.security import generate_password_hash

from .routes.auth import auth_bp
from .routes.health import health_bp
from .routes.maintenance import maintenance_bp
from .routes.tickets import tickets_bp


def create_app(test_config=None):
    project_root = Path(__file__).resolve().parents[2]
    load_dotenv(project_root / ".env")

    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "").lower() == "true",
        DB_HOST=os.getenv("DB_HOST", "localhost"),
        DB_PORT=int(os.getenv("DB_PORT", "5433")),
        DB_NAME=os.getenv("DB_NAME", "it_help_desk"),
        DB_USER=os.getenv("DB_USER", "helpdesk_app"),
        DB_PASSWORD=os.getenv("HELPDESK_DB_PASSWORD", ""),
        GITHUB_MAINTENANCE_REPOSITORY=os.getenv(
            "GITHUB_MAINTENANCE_REPOSITORY",
            "VictorDelgadoJ-Ops/SDEV-265-IT-Help-Desk-Ticket-System",
        ),
        GITHUB_MAINTENANCE_TOKEN=os.getenv("GITHUB_MAINTENANCE_TOKEN", ""),
    )
    if test_config is not None:
        app.config.update(test_config)

    if not os.getenv("FLASK_SECRET_KEY") and not app.testing:
        app.logger.warning(
            "FLASK_SECRET_KEY is not set; sessions will be invalidated when Flask restarts"
        )

    @app.cli.command("create-manager")
    def create_manager():
        """Create the initial manager account; manager signup is not public."""
        email = click.prompt("Manager email").strip().lower()
        first_name = click.prompt("First name").strip()
        last_name = click.prompt("Last name").strip()
        password = click.prompt("Password", hide_input=True, confirmation_prompt=True)

        if not email or not first_name or not last_name or len(password) < 8:
            raise click.ClickException(
                "Email and names are required, and the password must be at least 8 characters."
            )

        try:
            with psycopg.connect(
                host=app.config["DB_HOST"],
                port=app.config["DB_PORT"],
                dbname=app.config["DB_NAME"],
                user=app.config["DB_USER"],
                password=app.config["DB_PASSWORD"],
                connect_timeout=3,
            ) as connection:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_advisory_xact_lock(265, 1)")
                    cursor.execute(
                        """
                        SELECT 1
                        FROM "User" AS u
                        JOIN "Role" AS r ON r."roleID" = u."roleID"
                        WHERE r."roleName" = 'Manager'
                        LIMIT 1
                        """
                    )
                    if cursor.fetchone():
                        raise click.ClickException(
                            "A manager account already exists; only one is allowed."
                        )

                    cursor.execute(
                        """
                        INSERT INTO "User"
                            ("roleID", "firstName", "lastName", "email", "passwordHash")
                        SELECT "roleID", %s, %s, %s, %s
                        FROM "Role"
                        WHERE "roleName" = 'Manager'
                        RETURNING "userID"
                        """,
                        (
                            first_name,
                            last_name,
                            email,
                            generate_password_hash(password),
                        ),
                    )
                    if not cursor.fetchone():
                        raise click.ClickException(
                            "The Manager role is missing; initialize the database schema first."
                        )
        except psycopg.errors.UniqueViolation as error:
            raise click.ClickException("An account with that email already exists.") from error

        click.echo("Manager account created.")

    app.register_blueprint(auth_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(maintenance_bp)
    app.register_blueprint(tickets_bp)
    return app

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, abort, send_from_directory
import click
import psycopg
from werkzeug.security import generate_password_hash
from werkzeug.utils import safe_join

from .database import connect_database
from .routes.auth import auth_bp
from .routes.health import health_bp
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
        DB_PORT=int(os.getenv("DB_PORT", os.getenv("POSTGRES_PORT", "5433"))),
        DB_NAME=os.getenv("DB_NAME", "it_help_desk"),
        DB_USER=os.getenv("DB_USER", "helpdesk_app"),
        DB_PASSWORD=os.getenv("HELPDESK_DB_PASSWORD", ""),
        DATABASE_URL=os.getenv("DATABASE_URL"),
        FRONTEND_DIST=str(project_root / "frontend" / "dist"),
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
            with connect_database(app.config) as connection:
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
    app.register_blueprint(tickets_bp)

    frontend_dist = Path(app.config["FRONTEND_DIST"])
    if frontend_dist.is_dir():

        @app.get("/")
        def frontend_index():
            return send_from_directory(frontend_dist, "index.html")

        @app.get("/<path:path>")
        def frontend_assets(path):
            if path == "api" or path.startswith("api/"):
                abort(404)

            asset_path = safe_join(str(frontend_dist), path)
            if asset_path and Path(asset_path).is_file():
                return send_from_directory(frontend_dist, path)

            return send_from_directory(frontend_dist, "index.html")

    return app

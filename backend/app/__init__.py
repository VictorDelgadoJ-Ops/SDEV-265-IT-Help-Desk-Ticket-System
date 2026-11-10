import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask

from .routes.health import health_bp


def create_app(test_config=None):
    project_root = Path(__file__).resolve().parents[2]
    load_dotenv(project_root / ".env")

    app = Flask(__name__)
    app.config.from_mapping(
        DB_HOST=os.getenv("DB_HOST", "localhost"),
        DB_PORT=int(os.getenv("DB_PORT", "5433")),
        DB_NAME=os.getenv("DB_NAME", "it_help_desk"),
        DB_USER=os.getenv("DB_USER", "helpdesk_app"),
        DB_PASSWORD=os.getenv("HELPDESK_DB_PASSWORD", ""),
    )
    if test_config is not None:
        app.config.update(test_config)

    app.register_blueprint(health_bp)
    return app

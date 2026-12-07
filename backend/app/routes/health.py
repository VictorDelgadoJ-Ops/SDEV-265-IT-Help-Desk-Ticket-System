import psycopg
from flask import Blueprint, current_app

from ..database import connect_database


health_bp = Blueprint("health", __name__)


@health_bp.get("/api/health")
def health():
    return {"status": "ok"}


@health_bp.get("/api/health/database")
def database_health():
    try:
        with connect_database(current_app.config) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
    except psycopg.Error as error:
        current_app.logger.error("Database health check failed: %s", error)
        return {"status": "error", "database": "unavailable"}, 503

    return {"status": "ok", "database": "connected"}

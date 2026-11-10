import psycopg
from flask import Blueprint, current_app


health_bp = Blueprint("health", __name__)


@health_bp.get("/api/health")
def health():
    return {"status": "ok"}


@health_bp.get("/api/health/database")
def database_health():
    try:
        with psycopg.connect(
            host=current_app.config["DB_HOST"],
            port=current_app.config["DB_PORT"],
            dbname=current_app.config["DB_NAME"],
            user=current_app.config["DB_USER"],
            password=current_app.config["DB_PASSWORD"],
            connect_timeout=3,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
    except psycopg.Error as error:
        current_app.logger.error("Database health check failed: %s", error)
        return {"status": "error", "database": "unavailable"}, 503

    return {"status": "ok", "database": "connected"}

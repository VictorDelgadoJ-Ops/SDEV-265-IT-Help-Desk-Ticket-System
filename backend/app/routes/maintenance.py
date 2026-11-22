import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import psycopg
from flask import Blueprint, current_app, session


maintenance_bp = Blueprint("maintenance", __name__)
CHECK_NAMES = {
    "Backend validation tests",
    "Frontend validation tests",
    "Frontend production build",
    "Python dependency updates",
    "JavaScript dependency updates",
}


class GitHubApiError(Exception):
    pass


def _connect():
    return psycopg.connect(
        host=current_app.config["DB_HOST"],
        port=current_app.config["DB_PORT"],
        dbname=current_app.config["DB_NAME"],
        user=current_app.config["DB_USER"],
        password=current_app.config["DB_PASSWORD"],
        connect_timeout=3,
    )


def _current_role():
    user_id = session.get("user_id")
    if user_id is None:
        return None

    with _connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT r."roleName"
                FROM "User" AS u
                JOIN "Role" AS r ON r."roleID" = u."roleID"
                WHERE u."userID" = %s AND u."active" = TRUE
                """,
                (user_id,),
            )
            row = cursor.fetchone()
    return row[0] if row else None


def _github_get(endpoint, token):
    repository = current_app.config["GITHUB_MAINTENANCE_REPOSITORY"]
    url = f"https://api.github.com/repos/{repository}/{endpoint}"
    request = Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "it-help-desk-maintenance-dashboard",
        },
    )
    try:
        with urlopen(request, timeout=8) as response:
            return json.load(response)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
        raise GitHubApiError("Unable to retrieve GitHub Actions results.") from error


@maintenance_bp.get("/api/maintenance/runs")
def maintenance_runs():
    role = _current_role()
    if role is None:
        return {"error": "Sign in to continue."}, 401
    if role != "Manager":
        return {"error": "Only managers can view maintenance checks."}, 403

    token = current_app.config["GITHUB_MAINTENANCE_TOKEN"]
    if not token:
        return {
            "error": (
                "GitHub Actions history is not configured. Set "
                "GITHUB_MAINTENANCE_TOKEN in the backend environment."
            )
        }, 503

    try:
        result = _github_get(
            "actions/workflows/maintenance.yml/runs?per_page=10",
            token,
        )
        runs = []
        for run in result.get("workflow_runs", []):
            run_id = run.get("id")
            if not isinstance(run_id, int):
                raise GitHubApiError("GitHub returned an invalid workflow run.")
            jobs_result = _github_get(
                f"actions/runs/{run_id}/jobs?per_page=100",
                token,
            )
            checks = [
                {
                    "name": step["name"],
                    "status": step.get("status"),
                    "conclusion": step.get("conclusion"),
                }
                for job in jobs_result.get("jobs", [])
                for step in job.get("steps", [])
                if step.get("name") in CHECK_NAMES
            ]
            runs.append(
                {
                    "id": run_id,
                    "title": run.get("display_title", run.get("name", "Maintenance checks")),
                    "status": run.get("status"),
                    "conclusion": run.get("conclusion"),
                    "createdAt": run.get("created_at"),
                    "url": run.get("html_url"),
                    "checks": checks,
                }
            )
    except GitHubApiError as error:
        current_app.logger.error("Maintenance history request failed: %s", error)
        return {"error": str(error)}, 502

    return {"runs": runs}

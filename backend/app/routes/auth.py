import psycopg
from flask import Blueprint, current_app, request, session
from werkzeug.security import check_password_hash, generate_password_hash


auth_bp = Blueprint("auth", __name__)
PUBLIC_ROLES = {"User", "Technician"}


def _connect():
    return psycopg.connect(
        host=current_app.config["DB_HOST"],
        port=current_app.config["DB_PORT"],
        dbname=current_app.config["DB_NAME"],
        user=current_app.config["DB_USER"],
        password=current_app.config["DB_PASSWORD"],
        connect_timeout=3,
    )


def _user_json(row):
    return {
        "id": row[0],
        "firstName": row[1],
        "lastName": row[2],
        "email": row[3],
        "role": row[4],
    }


def _find_user(cursor, user_id):
    cursor.execute(
        """
        SELECT u."userID", u."firstName", u."lastName", u."email", r."roleName"
        FROM "User" AS u
        JOIN "Role" AS r ON r."roleID" = u."roleID"
        WHERE u."userID" = %s AND u."active" = TRUE
        """,
        (user_id,),
    )
    return cursor.fetchone()


@auth_bp.post("/api/auth/register")
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {"error": "Provide account details as JSON."}, 400

    first_name = data.get("firstName", "")
    last_name = data.get("lastName", "")
    email = data.get("email", "")
    password = data.get("password", "")
    role = data.get("role", "User")

    if not isinstance(first_name, str) or not first_name.strip() or len(first_name.strip()) > 100:
        return {"error": "First name is required and must be 100 characters or fewer."}, 400
    if not isinstance(last_name, str) or not last_name.strip() or len(last_name.strip()) > 100:
        return {"error": "Last name is required and must be 100 characters or fewer."}, 400
    if (
        not isinstance(email, str)
        or len(email) > 255
        or email.count("@") != 1
        or any(char.isspace() for char in email)
    ):
        return {"error": "Enter a valid email address."}, 400
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        return {"error": "Password must be between 8 and 128 characters."}, 400
    if not isinstance(role, str) or role not in PUBLIC_ROLES:
        return {"error": "Choose either the User or Technician role."}, 400

    first_name = first_name.strip()
    last_name = last_name.strip()
    email = email.strip().lower()

    try:
        with _connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO "User"
                        ("roleID", "firstName", "lastName", "email", "passwordHash")
                    SELECT "roleID", %s, %s, %s, %s
                    FROM "Role"
                    WHERE "roleName" = %s
                    RETURNING "userID"
                    """,
                    (
                        first_name,
                        last_name,
                        email,
                        generate_password_hash(password),
                        role,
                    ),
                )
                row = cursor.fetchone()
                if row is None:
                    current_app.logger.error("Required signup role is missing: %s", role)
                    return {"error": "Account registration is temporarily unavailable."}, 503
                user = _find_user(cursor, row[0])
    except psycopg.errors.UniqueViolation:
        return {"error": "An account with that email already exists."}, 409

    session.clear()
    session["user_id"] = user[0]
    return {"user": _user_json(user)}, 201


@auth_bp.post("/api/auth/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {"error": "Provide your email and password as JSON."}, 400

    email = data.get("email", "")
    password = data.get("password", "")
    if not isinstance(email, str) or not email.strip() or not isinstance(password, str):
        return {"error": "Email and password are required."}, 400
    email = email.strip().lower()

    with _connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT u."userID", u."firstName", u."lastName", u."email",
                       r."roleName", u."passwordHash"
                FROM "User" AS u
                JOIN "Role" AS r ON r."roleID" = u."roleID"
                WHERE LOWER(u."email") = %s AND u."active" = TRUE
                """,
                (email,),
            )
            row = cursor.fetchone()

    if row is None or not check_password_hash(row[5], password):
        return {"error": "Email or password is incorrect."}, 401

    session.clear()
    session["user_id"] = row[0]
    return {"user": _user_json(row)}


@auth_bp.get("/api/auth/me")
def current_user():
    user_id = session.get("user_id")
    if user_id is None:
        return {"error": "Sign in to continue."}, 401

    with _connect() as connection:
        with connection.cursor() as cursor:
            user = _find_user(cursor, user_id)

    if user is None:
        session.clear()
        return {"error": "Sign in to continue."}, 401
    return {"user": _user_json(user)}


@auth_bp.post("/api/auth/logout")
def logout():
    session.clear()
    return {"status": "ok"}

import psycopg
from flask import Blueprint, current_app, request, session


tickets_bp = Blueprint("tickets", __name__)
TICKET_PRIORITIES = {"Low", "Medium", "High"}
TICKET_STATUSES = {"Open", "In Progress", "Waiting on Requester", "Resolved", "Closed"}


def _connect():
    return psycopg.connect(
        host=current_app.config["DB_HOST"],
        port=current_app.config["DB_PORT"],
        dbname=current_app.config["DB_NAME"],
        user=current_app.config["DB_USER"],
        password=current_app.config["DB_PASSWORD"],
        connect_timeout=3,
    )


def _current_user(cursor):
    user_id = session.get("user_id")
    if user_id is None:
        return None

    cursor.execute(
        """
        SELECT u."userID", u."roleID", r."roleName"
        FROM "User" AS u
        JOIN "Role" AS r ON r."roleID" = u."roleID"
        WHERE u."userID" = %s AND u."active" = TRUE
        """,
        (user_id,),
    )
    user = cursor.fetchone()
    if user is None:
        session.clear()
    return user


def _ticket_json(row):
    return {
        "id": row[0],
        "title": row[1],
        "description": row[2],
        "category": row[3],
        "subcategory": row[4],
        "status": row[5],
        "priority": row[6],
        "requester": row[7],
        "assignedTo": row[8],
        "assignee": row[9],
        "createdAt": row[10].isoformat(),
        "updatedAt": row[11].isoformat(),
    }


def _comment_json(row):
    return {
        "id": row[0],
        "userId": row[1],
        "author": f"{row[2]} {row[3]}",
        "role": row[4],
        "text": row[5],
        "createdAt": row[6].isoformat(),
    }


def _can_access_ticket(user, ticket):
    if user[2] == "Manager":
        return True
    if user[2] == "User":
        return ticket[0] == user[0]
    if user[2] == "Technician":
        return ticket[1] == user[0] or (
            ticket[1] is None and ticket[2] not in {"Resolved", "Closed"}
        )
    return False


def _find_accessible_ticket(cursor, ticket_id, user):
    cursor.execute(
        """
        SELECT t."userID", t."assignedTo", ts."statusName"
        FROM "Ticket" AS t
        JOIN "TicketStatus" AS ts ON ts."statusID" = t."statusID"
        WHERE t."ticketID" = %s
        """,
        (ticket_id,),
    )
    ticket = cursor.fetchone()
    if ticket is None:
        return None, False
    return ticket, _can_access_ticket(user, ticket)


TICKET_SELECT = """
    SELECT t."ticketID", t."title", t."description", c."categoryName",
           s."subcategoryName", ts."statusName", t."priority",
           requester."firstName" || ' ' || requester."lastName",
           t."assignedTo",
           CASE WHEN technician."userID" IS NULL THEN NULL
                ELSE technician."firstName" || ' ' || technician."lastName" END,
           t."createdAt", t."updatedAt"
    FROM "Ticket" AS t
    JOIN "Category" AS c ON c."categoryID" = t."categoryID"
    LEFT JOIN "Subcategory" AS s ON s."subcategoryID" = t."subcategoryID"
    JOIN "TicketStatus" AS ts ON ts."statusID" = t."statusID"
    JOIN "User" AS requester ON requester."userID" = t."userID"
    LEFT JOIN "User" AS technician ON technician."userID" = t."assignedTo"
"""


@tickets_bp.get("/api/tickets")
def list_tickets():
    with _connect() as connection:
        with connection.cursor() as cursor:
            user = _current_user(cursor)
            if user is None:
                return {"error": "Sign in to continue."}, 401

            conditions = []
            parameters = []
            if user[2] == "User":
                conditions.append('t."userID" = %s')
                parameters.append(user[0])
            elif user[2] == "Technician":
                conditions.append(
                    '((t."assignedTo" IS NULL'
                    ' AND ts."statusName" NOT IN (\'Resolved\', \'Closed\'))'
                    ' OR t."assignedTo" = %s)'
                )
                parameters.append(user[0])
            elif user[2] != "Manager":
                return {"error": "Your account cannot access tickets."}, 403

            search = request.args.get("search", "").strip()
            status = request.args.get("status", "").strip()
            priority = request.args.get("priority", "").strip()
            category = request.args.get("category", "").strip()
            assignee = request.args.get("assignee", "").strip()

            if len(search) > 100:
                return {"error": "Search must be 100 characters or fewer."}, 400
            if status and status not in TICKET_STATUSES:
                return {"error": "Choose a valid ticket status."}, 400
            if priority and priority not in TICKET_PRIORITIES:
                return {"error": "Choose a valid priority."}, 400
            if len(category) > 100:
                return {"error": "Category must be 100 characters or fewer."}, 400

            if search:
                conditions.append('(t."title" ILIKE %s OR t."description" ILIKE %s)')
                search_pattern = f"%{search}%"
                parameters.extend((search_pattern, search_pattern))
            if status:
                conditions.append('ts."statusName" = %s')
                parameters.append(status)
            if priority:
                conditions.append('t."priority" = %s')
                parameters.append(priority)
            if category:
                conditions.append('c."categoryName" = %s')
                parameters.append(category)
            if assignee:
                if user[2] == "User":
                    return {"error": "Only support staff can filter by assignee."}, 403
                if assignee == "unassigned":
                    conditions.append('t."assignedTo" IS NULL')
                elif user[2] == "Technician":
                    if assignee != "mine":
                        return {"error": "Technicians can only filter their own assignments."}, 403
                    conditions.append('t."assignedTo" = %s')
                    parameters.append(user[0])
                else:
                    try:
                        assignee_id = int(assignee)
                    except ValueError:
                        return {"error": "Choose a valid technician."}, 400
                    if not 1 <= assignee_id <= 9_223_372_036_854_775_807:
                        return {"error": "Choose a valid technician."}, 400
                    conditions.append('t."assignedTo" = %s')
                    parameters.append(assignee_id)

            query = TICKET_SELECT
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
            query += ' ORDER BY t."updatedAt" DESC'
            cursor.execute(query, tuple(parameters))
            tickets = [_ticket_json(row) for row in cursor.fetchall()]

    return {"tickets": tickets}


@tickets_bp.get("/api/tickets/options")
def ticket_options():
    with _connect() as connection:
        with connection.cursor() as cursor:
            user = _current_user(cursor)
            if user is None:
                return {"error": "Sign in to continue."}, 401
            if user[2] not in {"User", "Technician", "Manager"}:
                return {"error": "Your account cannot access ticket options."}, 403

            cursor.execute(
                """
                SELECT c."categoryID", c."categoryName",
                       s."subcategoryID", s."subcategoryName"
                FROM "Category" AS c
                LEFT JOIN "Subcategory" AS s ON s."categoryID" = c."categoryID"
                ORDER BY c."categoryName", s."subcategoryName"
                """
            )
            category_rows = cursor.fetchall()
            categories_by_id = {}
            for category_id, category_name, subcategory_id, subcategory_name in category_rows:
                category = categories_by_id.setdefault(
                    category_id,
                    {"id": category_id, "name": category_name, "subcategories": []},
                )
                if subcategory_id is not None:
                    category["subcategories"].append(
                        {"id": subcategory_id, "name": subcategory_name}
                    )

            cursor.execute('SELECT "statusName" FROM "TicketStatus" ORDER BY "statusID"')
            statuses = [row[0] for row in cursor.fetchall()]
            technicians = []
            if user[2] == "Manager":
                cursor.execute(
                    """
                    SELECT u."userID", u."firstName", u."lastName"
                    FROM "User" AS u
                    JOIN "Role" AS r ON r."roleID" = u."roleID"
                    WHERE r."roleName" = 'Technician' AND u."active" = TRUE
                    ORDER BY u."firstName", u."lastName"
                    """
                )
                technicians = [
                    {"id": row[0], "name": f"{row[1]} {row[2]}"}
                    for row in cursor.fetchall()
                ]

    return {
        "categories": list(categories_by_id.values()),
        "statuses": statuses,
        "technicians": technicians,
    }


@tickets_bp.get("/api/tickets/metrics")
def ticket_metrics():
    with _connect() as connection:
        with connection.cursor() as cursor:
            user = _current_user(cursor)
            if user is None:
                return {"error": "Sign in to continue."}, 401
            if user[2] != "Manager":
                return {"error": "Only managers can view ticket metrics."}, 403

            cursor.execute(
                """
                SELECT COUNT(*),
                       COUNT(*) FILTER (WHERE ts."statusName" = 'Open'),
                       COUNT(*) FILTER (WHERE ts."statusName" = 'In Progress'),
                       COUNT(*) FILTER (WHERE ts."statusName" = 'Waiting on Requester'),
                       COUNT(*) FILTER (
                           WHERE ts."statusName" IN ('Resolved', 'Closed')
                       ),
                       COUNT(*) FILTER (
                           WHERE t."assignedTo" IS NULL
                             AND ts."statusName" NOT IN ('Resolved', 'Closed')
                       ),
                       AVG(EXTRACT(EPOCH FROM (t."completedAt" - t."createdAt")) / 3600)
                           FILTER (WHERE t."completedAt" IS NOT NULL)
                FROM "Ticket" AS t
                JOIN "TicketStatus" AS ts ON ts."statusID" = t."statusID"
                """
            )
            summary = cursor.fetchone()
            cursor.execute(
                """
                SELECT "priority", COUNT(*)
                FROM "Ticket"
                GROUP BY "priority"
                ORDER BY CASE "priority"
                    WHEN 'High' THEN 1
                    WHEN 'Medium' THEN 2
                    ELSE 3
                END
                """
            )
            priorities = cursor.fetchall()
            cursor.execute(
                """
                SELECT c."categoryName", COUNT(*)
                FROM "Ticket" AS t
                JOIN "Category" AS c ON c."categoryID" = t."categoryID"
                GROUP BY c."categoryName"
                ORDER BY COUNT(*) DESC, c."categoryName"
                """
            )
            categories = cursor.fetchall()

    return {
        "total": summary[0],
        "open": summary[1],
        "inProgress": summary[2],
        "waiting": summary[3],
        "resolved": summary[4],
        "unassigned": summary[5],
        "averageResolutionHours": (
            round(float(summary[6]), 1) if summary[6] is not None else None
        ),
        "byPriority": [{"priority": row[0], "count": row[1]} for row in priorities],
        "byCategory": [{"category": row[0], "count": row[1]} for row in categories],
    }


@tickets_bp.post("/api/tickets")
def create_ticket():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {"error": "Provide ticket details as JSON."}, 400

    title = data.get("title")
    description = data.get("description")
    category_id = data.get("categoryId")
    subcategory_id = data.get("subcategoryId")
    priority = data.get("priority", "Medium")
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 200:
        return {"error": "Title is required and must be 200 characters or fewer."}, 400
    if not isinstance(description, str) or not description.strip():
        return {"error": "Description is required."}, 400
    if isinstance(category_id, bool) or not isinstance(category_id, int):
        return {"error": "Choose a valid category."}, 400
    if subcategory_id is not None and (
        isinstance(subcategory_id, bool) or not isinstance(subcategory_id, int)
    ):
        return {"error": "Choose a valid subcategory."}, 400
    if not isinstance(priority, str) or priority not in {"Low", "Medium", "High"}:
        return {"error": "Choose a valid priority."}, 400

    with _connect() as connection:
        with connection.cursor() as cursor:
            user = _current_user(cursor)
            if user is None:
                return {"error": "Sign in to continue."}, 401
            if user[2] != "User":
                return {"error": "Only requesters can submit tickets."}, 403

            cursor.execute(
                """
                SELECT 1 FROM "Category" AS c
                WHERE c."categoryID" = %s
                  AND (%s::BIGINT IS NULL OR EXISTS (
                      SELECT 1 FROM "Subcategory" AS s
                      WHERE s."subcategoryID" = %s AND s."categoryID" = c."categoryID"
                  ))
                """,
                (category_id, subcategory_id, subcategory_id),
            )
            if cursor.fetchone() is None:
                return {"error": "Choose a subcategory within the selected category."}, 400

            cursor.execute(
                """
                INSERT INTO "Ticket"
                    ("userID", "categoryID", "subcategoryID", "statusID", "title", "description", "priority")
                SELECT %s, %s, %s, ts."statusID", %s, %s, %s
                FROM "TicketStatus" AS ts
                WHERE ts."statusName" = 'Open'
                RETURNING "ticketID"
                """,
                (
                    user[0],
                    category_id,
                    subcategory_id,
                    title.strip(),
                    description.strip(),
                    priority,
                ),
            )
            created = cursor.fetchone()
            if created is None:
                current_app.logger.error("Required Open ticket status is missing")
                return {"error": "Ticket submission is temporarily unavailable."}, 503
            ticket_id = created[0]
            cursor.execute(TICKET_SELECT + ' WHERE t."ticketID" = %s', (ticket_id,))
            ticket = _ticket_json(cursor.fetchone())

    return {"ticket": ticket}, 201


@tickets_bp.post("/api/tickets/<int:ticket_id>/claim")
def claim_ticket(ticket_id):
    with _connect() as connection:
        with connection.cursor() as cursor:
            user = _current_user(cursor)
            if user is None:
                return {"error": "Sign in to continue."}, 401
            if user[2] != "Technician":
                return {"error": "Only technicians can claim tickets."}, 403

            cursor.execute(
                """
                SELECT t."assignedTo", ts."statusName"
                FROM "Ticket" AS t
                JOIN "TicketStatus" AS ts ON ts."statusID" = t."statusID"
                WHERE t."ticketID" = %s
                """,
                (ticket_id,),
            )
            ticket = cursor.fetchone()
            if ticket is None:
                return {"error": "Ticket not found."}, 404
            if ticket[1] in {"Resolved", "Closed"}:
                return {"error": "Resolved or closed tickets cannot be claimed."}, 409
            if ticket[0] is not None:
                if ticket[0] == user[0]:
                    return {"status": "already_claimed"}
                return {"error": "This ticket has already been claimed."}, 409

            cursor.execute(
                "SELECT set_config('app.user_id', %s, TRUE)",
                (str(user[0]),),
            )
            cursor.execute(
                """
                UPDATE "Ticket"
                SET "assignedTo" = %s
                WHERE "ticketID" = %s
                  AND "assignedTo" IS NULL
                  AND "statusID" IN (
                      SELECT "statusID" FROM "TicketStatus"
                      WHERE "statusName" NOT IN ('Resolved', 'Closed')
                  )
                """,
                (user[0], ticket_id),
            )
            if cursor.rowcount != 1:
                return {"error": "This ticket has already been claimed."}, 409

    return {"status": "claimed"}


@tickets_bp.patch("/api/tickets/<int:ticket_id>")
def update_ticket(ticket_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data or set(data) - {"status", "assignedTo"}:
        return {"error": "Provide a status and/or technician assignment as JSON."}, 400

    with _connect() as connection:
        with connection.cursor() as cursor:
            user = _current_user(cursor)
            if user is None:
                return {"error": "Sign in to continue."}, 401
            if user[2] not in {"Technician", "Manager"}:
                return {"error": "Only support staff can update tickets."}, 403

            cursor.execute(
                'SELECT "assignedTo" FROM "Ticket" WHERE "ticketID" = %s',
                (ticket_id,),
            )
            ticket = cursor.fetchone()
            if ticket is None:
                return {"error": "Ticket not found."}, 404

            updates = []
            parameters = []
            if "status" in data:
                status = data["status"]
                if not isinstance(status, str):
                    return {"error": "Choose a valid ticket status."}, 400
                cursor.execute(
                    'SELECT "statusID" FROM "TicketStatus" WHERE "statusName" = %s',
                    (status,),
                )
                status_row = cursor.fetchone()
                if status_row is None:
                    return {"error": "Choose a valid ticket status."}, 400
                updates.append('"statusID" = %s')
                parameters.append(status_row[0])
                updates.append(
                    '"completedAt" = CASE WHEN %s THEN COALESCE("completedAt", NOW()) '
                    "ELSE NULL END"
                )
                parameters.append(status in {"Resolved", "Closed"})

            if "assignedTo" in data:
                assignee_id = data["assignedTo"]
                if user[2] != "Manager":
                    return {"error": "Only managers can assign technicians."}, 403
                if assignee_id is not None and (
                    isinstance(assignee_id, bool) or not isinstance(assignee_id, int)
                ):
                    return {"error": "Choose a valid technician."}, 400
                if assignee_id is not None:
                    cursor.execute(
                        """
                        SELECT 1 FROM "User" AS u
                        JOIN "Role" AS r ON r."roleID" = u."roleID"
                        WHERE u."userID" = %s AND u."active" = TRUE
                          AND r."roleName" = 'Technician'
                        """,
                        (assignee_id,),
                    )
                    if cursor.fetchone() is None:
                        return {"error": "Choose an active technician."}, 400
                updates.append('"assignedTo" = %s')
                parameters.append(assignee_id)

            if user[2] == "Technician":
                if "assignedTo" in data:
                    return {"error": "Only managers can assign technicians."}, 403
                if ticket[0] != user[0]:
                    return {"error": "Claim this ticket before updating it."}, 403

            cursor.execute(
                "SELECT set_config('app.user_id', %s, TRUE)",
                (str(user[0]),),
            )
            parameters.append(ticket_id)
            cursor.execute(
                f'UPDATE "Ticket" SET {", ".join(updates)} WHERE "ticketID" = %s',
                parameters,
            )
            cursor.execute(TICKET_SELECT + ' WHERE t."ticketID" = %s', (ticket_id,))
            updated_ticket = _ticket_json(cursor.fetchone())

    return {"ticket": updated_ticket}


@tickets_bp.get("/api/tickets/<int:ticket_id>/comments")
def list_ticket_comments(ticket_id):
    with _connect() as connection:
        with connection.cursor() as cursor:
            user = _current_user(cursor)
            if user is None:
                return {"error": "Sign in to continue."}, 401

            ticket, can_access = _find_accessible_ticket(cursor, ticket_id, user)
            if ticket is None:
                return {"error": "Ticket not found."}, 404
            if not can_access:
                return {"error": "You cannot access this ticket."}, 403

            cursor.execute(
                """
                SELECT c."commentID", c."userID", u."firstName", u."lastName",
                       r."roleName", c."commentText", c."createdAt"
                FROM "TicketComment" AS c
                JOIN "User" AS u ON u."userID" = c."userID"
                JOIN "Role" AS r ON r."roleID" = u."roleID"
                WHERE c."ticketID" = %s
                ORDER BY c."createdAt", c."commentID"
                """,
                (ticket_id,),
            )
            comments = [_comment_json(row) for row in cursor.fetchall()]

    return {"comments": comments}


@tickets_bp.post("/api/tickets/<int:ticket_id>/comments")
def create_ticket_comment(ticket_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or set(data) != {"text"}:
        return {"error": "Provide a comment as JSON."}, 400
    text = data["text"]
    if not isinstance(text, str) or not text.strip() or len(text.strip()) > 2000:
        return {"error": "Comment is required and must be 2000 characters or fewer."}, 400
    text = text.strip()

    with _connect() as connection:
        with connection.cursor() as cursor:
            user = _current_user(cursor)
            if user is None:
                return {"error": "Sign in to continue."}, 401

            ticket, can_access = _find_accessible_ticket(cursor, ticket_id, user)
            if ticket is None:
                return {"error": "Ticket not found."}, 404
            if not can_access:
                return {"error": "You cannot access this ticket."}, 403

            cursor.execute(
                """
                INSERT INTO "TicketComment" ("ticketID", "userID", "commentText")
                VALUES (%s, %s, %s)
                RETURNING "commentID"
                """,
                (ticket_id, user[0], text),
            )
            comment_id = cursor.fetchone()[0]
            cursor.execute(
                """
                SELECT c."commentID", c."userID", u."firstName", u."lastName",
                       r."roleName", c."commentText", c."createdAt"
                FROM "TicketComment" AS c
                JOIN "User" AS u ON u."userID" = c."userID"
                JOIN "Role" AS r ON r."roleID" = u."roleID"
                WHERE c."commentID" = %s
                """,
                (comment_id,),
            )
            comment = _comment_json(cursor.fetchone())

    return {"comment": comment}, 201

BEGIN;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM "User" AS u
        JOIN "Role" AS r ON r."roleID" = u."roleID"
        WHERE r."roleName" = 'User' AND u."active" = TRUE
    ) THEN
        RAISE EXCEPTION 'Create a User account before loading demo tickets.';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM "User" AS u
        JOIN "Role" AS r ON r."roleID" = u."roleID"
        WHERE r."roleName" = 'Technician' AND u."active" = TRUE
    ) THEN
        RAISE EXCEPTION 'Create a Technician account before loading demo tickets.';
    END IF;
END;
$$;

WITH
requester AS (
    SELECT u."userID"
    FROM "User" AS u
    JOIN "Role" AS r ON r."roleID" = u."roleID"
    WHERE r."roleName" = 'User' AND u."active" = TRUE
    ORDER BY u."userID"
    LIMIT 1
),
technician AS (
    SELECT u."userID"
    FROM "User" AS u
    JOIN "Role" AS r ON r."roleID" = u."roleID"
    WHERE r."roleName" = 'Technician' AND u."active" = TRUE
    ORDER BY u."userID"
    LIMIT 1
),
examples (
    title, description, category, subcategory, priority, status, assigned, age_days
) AS (
    VALUES
        (
            'Demo: Laptop cannot connect to Wi-Fi',
            'The laptop can see the campus network but cannot connect.',
            'Network', 'Wi-Fi', 'High', 'Open', FALSE, 2
        ),
        (
            'Demo: Install project software',
            'Please install the approved design software for a class project.',
            'Software', 'Installation or update', 'Medium', 'In Progress', TRUE, 1
        ),
        (
            'Demo: Shared printer queue is offline',
            'The department printer is online, but submitted jobs are not printing.',
            'Hardware', 'Printer or peripheral', 'Low', 'Waiting on Requester', TRUE, 3
        ),
        (
            'Demo: Account access restored',
            'The account was locked after several unsuccessful sign-in attempts.',
            'Account Access', 'Password reset', 'Low', 'Resolved', TRUE, 5
        )
)
INSERT INTO "Ticket" (
    "userID", "assignedTo", "categoryID", "subcategoryID", "statusID",
    "title", "description", "priority", "createdAt", "updatedAt", "completedAt"
)
SELECT
    requester."userID",
    CASE WHEN examples.assigned THEN technician."userID" ELSE NULL END,
    category."categoryID",
    subcategory."subcategoryID",
    status."statusID",
    examples.title,
    examples.description,
    examples.priority,
    NOW() - examples.age_days * INTERVAL '1 day',
    NOW() - examples.age_days * INTERVAL '1 day',
    CASE
        WHEN status."statusName" IN ('Resolved', 'Closed')
        THEN NOW() - examples.age_days * INTERVAL '1 day' + INTERVAL '30 minutes'
        ELSE NULL
    END
FROM examples
CROSS JOIN requester
CROSS JOIN technician
JOIN "Category" AS category ON category."categoryName" = examples.category
JOIN "Subcategory" AS subcategory
    ON subcategory."categoryID" = category."categoryID"
   AND subcategory."subcategoryName" = examples.subcategory
JOIN "TicketStatus" AS status ON status."statusName" = examples.status
WHERE NOT EXISTS (
    SELECT 1
    FROM "Ticket" AS existing
    WHERE existing."title" = examples.title
);

COMMIT;

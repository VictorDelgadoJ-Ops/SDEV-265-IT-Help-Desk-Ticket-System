BEGIN;

CREATE TABLE "Role" (
    "roleID" BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    "roleName" VARCHAR(50) NOT NULL UNIQUE CHECK (BTRIM("roleName") <> ''),
    "description" TEXT
);

CREATE TABLE "User" (
    "userID" BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    "roleID" BIGINT NOT NULL REFERENCES "Role"("roleID") ON DELETE RESTRICT,
    "firstName" VARCHAR(100) NOT NULL CHECK (BTRIM("firstName") <> ''),
    "lastName" VARCHAR(100) NOT NULL CHECK (BTRIM("lastName") <> ''),
    "email" VARCHAR(255) NOT NULL CHECK (BTRIM("email") <> ''),
    "passwordHash" TEXT NOT NULL CHECK (BTRIM("passwordHash") <> ''),
    "active" BOOLEAN NOT NULL DEFAULT TRUE,
    "createdAt" TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX "userEmailLowerUnique" ON "User" (LOWER("email"));

CREATE TABLE "Category" (
    "categoryID" BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    "categoryName" VARCHAR(100) NOT NULL UNIQUE CHECK (BTRIM("categoryName") <> ''),
    "description" TEXT
);

CREATE TABLE "Subcategory" (
    "subcategoryID" BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    "categoryID" BIGINT NOT NULL REFERENCES "Category"("categoryID") ON DELETE RESTRICT,
    "subcategoryName" VARCHAR(100) NOT NULL CHECK (BTRIM("subcategoryName") <> ''),
    "description" TEXT,
    UNIQUE ("categoryID", "subcategoryName"),
    UNIQUE ("categoryID", "subcategoryID")
);

CREATE TABLE "TicketStatus" (
    "statusID" BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    "statusName" VARCHAR(50) NOT NULL UNIQUE CHECK (BTRIM("statusName") <> ''),
    "description" TEXT
);

CREATE TABLE "Ticket" (
    "ticketID" BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    "userID" BIGINT NOT NULL REFERENCES "User"("userID") ON DELETE RESTRICT,
    "assignedTo" BIGINT REFERENCES "User"("userID") ON DELETE SET NULL,
    "categoryID" BIGINT NOT NULL REFERENCES "Category"("categoryID") ON DELETE RESTRICT,
    "subcategoryID" BIGINT,
    "statusID" BIGINT NOT NULL REFERENCES "TicketStatus"("statusID") ON DELETE RESTRICT,
    "title" VARCHAR(200) NOT NULL CHECK (BTRIM("title") <> ''),
    "description" TEXT NOT NULL CHECK (BTRIM("description") <> ''),
    "createdAt" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "updatedAt" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    "completedAt" TIMESTAMPTZ,
    FOREIGN KEY ("categoryID", "subcategoryID")
        REFERENCES "Subcategory"("categoryID", "subcategoryID")
        ON DELETE RESTRICT
);

CREATE TABLE "TicketComment" (
    "commentID" BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    "ticketID" BIGINT NOT NULL REFERENCES "Ticket"("ticketID") ON DELETE CASCADE,
    "userID" BIGINT NOT NULL REFERENCES "User"("userID") ON DELETE RESTRICT,
    "commentText" TEXT NOT NULL CHECK (BTRIM("commentText") <> ''),
    "createdAt" TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE "TicketHistory" (
    "historyID" BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    "ticketID" BIGINT NOT NULL REFERENCES "Ticket"("ticketID") ON DELETE RESTRICT,
    "statusID" BIGINT NOT NULL REFERENCES "TicketStatus"("statusID") ON DELETE RESTRICT,
    "updatedBy" BIGINT NOT NULL REFERENCES "User"("userID") ON DELETE RESTRICT,
    "notes" TEXT NOT NULL,
    "oldValues" JSONB,
    "newValues" JSONB NOT NULL,
    "updatedAt" TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX "ticketUserCreatedIndex" ON "Ticket" ("userID", "createdAt" DESC);
CREATE INDEX "ticketAssigneeStatusIndex" ON "Ticket" ("assignedTo", "statusID");
CREATE INDEX "ticketStatusCreatedIndex" ON "Ticket" ("statusID", "createdAt" DESC);
CREATE INDEX "ticketCommentTicketCreatedIndex" ON "TicketComment" ("ticketID", "createdAt");
CREATE INDEX "ticketHistoryTicketUpdatedIndex" ON "TicketHistory" ("ticketID", "updatedAt" DESC);

CREATE FUNCTION "setTicketUpdatedAt"()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW."updatedAt" = NOW();
    RETURN NEW;
END;
$$;

CREATE TRIGGER "ticketSetUpdatedAt"
BEFORE UPDATE ON "Ticket"
FOR EACH ROW
EXECUTE FUNCTION "setTicketUpdatedAt"();

CREATE FUNCTION "recordTicketHistory"()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    actor_id BIGINT;
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO "TicketHistory" ("ticketID", "statusID", "updatedBy", "notes", "newValues")
        VALUES (NEW."ticketID", NEW."statusID", NEW."userID", 'Ticket created', TO_JSONB(NEW));
        RETURN NEW;
    END IF;

    IF (TO_JSONB(OLD) - 'updatedAt') IS NOT DISTINCT FROM (TO_JSONB(NEW) - 'updatedAt') THEN
        RETURN NEW;
    END IF;

    actor_id := NULLIF(CURRENT_SETTING('app.user_id', TRUE), '')::BIGINT;
    IF actor_id IS NULL THEN
        RAISE EXCEPTION 'Set app.user_id to the authenticated user ID before updating a ticket';
    END IF;

    INSERT INTO "TicketHistory" ("ticketID", "statusID", "updatedBy", "notes", "oldValues", "newValues")
    VALUES (NEW."ticketID", NEW."statusID", actor_id, 'Ticket updated', TO_JSONB(OLD), TO_JSONB(NEW));
    RETURN NEW;
END;
$$;

CREATE TRIGGER "ticketRecordHistory"
AFTER INSERT OR UPDATE ON "Ticket"
FOR EACH ROW
EXECUTE FUNCTION "recordTicketHistory"();

INSERT INTO "Role" ("roleName", "description") VALUES
    ('User', 'Can submit tickets and view their own requests'),
    ('Technician', 'Can view and update assigned or available tickets'),
    ('Manager', 'Can oversee tickets, assign technicians, and review ticket history');

INSERT INTO "TicketStatus" ("statusName", "description") VALUES
    ('Open', 'New ticket awaiting review'),
    ('In Progress', 'A technician is working on the ticket'),
    ('Waiting on Requester', 'Waiting for more information from the requester'),
    ('Resolved', 'The reported issue has been resolved'),
    ('Closed', 'The ticket has been closed');

INSERT INTO "Category" ("categoryName", "description") VALUES
    ('Hardware', 'Computers, printers, and other physical equipment'),
    ('Software', 'Applications, operating systems, and software access'),
    ('Network', 'Wi-Fi, wired network, and connectivity issues'),
    ('Account Access', 'Password resets and account or permission issues'),
    ('Other', 'IT requests that do not fit another category');

INSERT INTO "Subcategory" ("categoryID", "subcategoryName", "description")
SELECT c."categoryID", s.subcategory_name, s.description
FROM "Category" AS c
JOIN (VALUES
    ('Hardware', 'Computer or laptop', 'Desktop, laptop, or workstation issue'),
    ('Hardware', 'Printer or peripheral', 'Printer, monitor, keyboard, or other peripheral'),
    ('Software', 'Installation or update', 'Software installation or update request'),
    ('Software', 'Application issue', 'An application is not working as expected'),
    ('Network', 'Wi-Fi', 'Wireless network connectivity issue'),
    ('Network', 'Wired connection', 'Wired network connectivity issue'),
    ('Account Access', 'Password reset', 'Password reset or account recovery'),
    ('Account Access', 'Permissions', 'Request for access or permissions'),
    ('Other', 'General request', 'Other IT support request')
) AS s(category_name, subcategory_name, description)
    ON c."categoryName" = s.category_name;

COMMIT;

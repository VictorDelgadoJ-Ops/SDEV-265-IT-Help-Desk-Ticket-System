BEGIN;

ALTER TABLE "Ticket"
    ADD COLUMN "priority" VARCHAR(20) NOT NULL DEFAULT 'Medium'
    CHECK ("priority" IN ('Low', 'Medium', 'High'));

ALTER TABLE "Ticket"
    ADD CONSTRAINT "ticketCompletedAtAfterCreatedCheck"
    CHECK ("completedAt" IS NULL OR "completedAt" >= "createdAt");

CREATE INDEX "ticketPriorityCreatedIndex"
    ON "Ticket" ("priority", "createdAt" DESC);

CREATE INDEX "ticketCategoryCreatedIndex"
    ON "Ticket" ("categoryID", "createdAt" DESC);

COMMIT;

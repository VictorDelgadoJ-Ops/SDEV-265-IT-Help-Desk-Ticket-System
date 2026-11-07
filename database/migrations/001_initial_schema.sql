BEGIN;

CREATE TABLE users (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL CHECK (BTRIM(full_name) <> ''),
    email VARCHAR(255) NOT NULL CHECK (BTRIM(email) <> ''),
    password_hash TEXT NOT NULL CHECK (BTRIM(password_hash) <> ''),
    role VARCHAR(20) NOT NULL DEFAULT 'user'
        CHECK (role IN ('user', 'technician', 'manager')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX users_email_lower_unique ON users (LOWER(email));

CREATE TABLE ticket_categories (
    id SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE CHECK (BTRIM(name) <> ''),
    description TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE tickets (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    requester_id BIGINT NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    assigned_to BIGINT REFERENCES users(id) ON DELETE SET NULL,
    category_id SMALLINT NOT NULL REFERENCES ticket_categories(id) ON DELETE RESTRICT,
    title VARCHAR(200) NOT NULL CHECK (BTRIM(title) <> ''),
    description TEXT NOT NULL CHECK (BTRIM(description) <> ''),
    status VARCHAR(30) NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'in_progress', 'waiting_on_requester', 'resolved', 'closed')),
    priority VARCHAR(20) NOT NULL DEFAULT 'medium'
        CHECK (priority IN ('low', 'medium', 'high', 'urgent')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);

CREATE TABLE ticket_comments (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id BIGINT NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    author_id BIGINT NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    body TEXT NOT NULL CHECK (BTRIM(body) <> ''),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE ticket_history (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id BIGINT NOT NULL REFERENCES tickets(id) ON DELETE RESTRICT,
    changed_by BIGINT NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    action VARCHAR(20) NOT NULL CHECK (action IN ('created', 'updated')),
    old_values JSONB,
    new_values JSONB NOT NULL,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX tickets_requester_created_idx ON tickets (requester_id, created_at DESC);
CREATE INDEX tickets_assignee_status_idx ON tickets (assigned_to, status);
CREATE INDEX tickets_status_created_idx ON tickets (status, created_at DESC);
CREATE INDEX ticket_comments_ticket_created_idx ON ticket_comments (ticket_id, created_at);
CREATE INDEX ticket_history_ticket_changed_idx ON ticket_history (ticket_id, changed_at DESC);

CREATE FUNCTION set_ticket_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

CREATE TRIGGER tickets_set_updated_at
BEFORE UPDATE ON tickets
FOR EACH ROW
EXECUTE FUNCTION set_ticket_updated_at();

CREATE FUNCTION record_ticket_history()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    actor_id BIGINT;
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO ticket_history (ticket_id, changed_by, action, new_values)
        VALUES (NEW.id, NEW.requester_id, 'created', TO_JSONB(NEW));
        RETURN NEW;
    END IF;

    IF (TO_JSONB(OLD) - 'updated_at') IS NOT DISTINCT FROM (TO_JSONB(NEW) - 'updated_at') THEN
        RETURN NEW;
    END IF;

    actor_id := NULLIF(CURRENT_SETTING('app.user_id', TRUE), '')::BIGINT;
    IF actor_id IS NULL THEN
        RAISE EXCEPTION 'Set app.user_id to the authenticated user ID before updating a ticket';
    END IF;

    INSERT INTO ticket_history (ticket_id, changed_by, action, old_values, new_values)
    VALUES (NEW.id, actor_id, 'updated', TO_JSONB(OLD), TO_JSONB(NEW));
    RETURN NEW;
END;
$$;

CREATE TRIGGER tickets_record_history
AFTER INSERT OR UPDATE ON tickets
FOR EACH ROW
EXECUTE FUNCTION record_ticket_history();

INSERT INTO ticket_categories (name, description) VALUES
    ('Hardware', 'Computers, printers, and other physical equipment'),
    ('Software', 'Applications, operating systems, and software access'),
    ('Network', 'Wi-Fi, wired network, and connectivity issues'),
    ('Account access', 'Password resets and account or permission issues'),
    ('Other', 'IT requests that do not fit another category');

COMMIT;

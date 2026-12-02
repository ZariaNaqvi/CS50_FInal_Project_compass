-- The following schema was generated with the help of Claude Code and then
-- reviewed/modified by [names] to [describe what was changed, or "verify behavior"].

-- Compass schema. Every date is TEXT 'YYYY-MM-DD'. Value rules are checked in app.py.

-- One row per account. Only the password's hash is stored, never the password.
CREATE TABLE users (
    id        INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
    username  TEXT NOT NULL UNIQUE,
    hash      TEXT NOT NULL
);

-- One row per comp a user is doing. user_id says who owns it.
CREATE TABLE comps (
    id          INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
    user_id     INTEGER NOT NULL,
    name        TEXT NOT NULL,
    club        TEXT NOT NULL,
    start_date  TEXT NOT NULL,
    end_date    TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- One row per requirement of a comp.
-- kind 'count': target_count set, done_count counts progress, due_date is NULL.
-- kind 'deadline': due_date set, is_done is 0 or 1, target_count is NULL.
CREATE TABLE requirements (
    id            INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
    comp_id       INTEGER NOT NULL,
    title         TEXT NOT NULL,
    kind          TEXT NOT NULL,
    target_count  INTEGER,
    done_count    INTEGER NOT NULL DEFAULT 0,
    due_date      TEXT,
    is_done       INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (comp_id) REFERENCES comps(id)
);

-- Every template is public. Only the author can delete it.
CREATE TABLE templates (
    id             INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
    user_id        INTEGER NOT NULL,
    name           TEXT NOT NULL,
    club           TEXT NOT NULL,
    description    TEXT NOT NULL DEFAULT '',
    duration_days  INTEGER NOT NULL,
    copy_count     INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Deadlines are stored as day_offset (days after the comp's start), not dates.
CREATE TABLE template_requirements (
    id            INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
    template_id   INTEGER NOT NULL,
    title         TEXT NOT NULL,
    kind          TEXT NOT NULL,
    target_count  INTEGER,
    day_offset    INTEGER,
    FOREIGN KEY (template_id) REFERENCES templates(id)
);

-- requirement_id is optional (NULL means not linked).
-- Each chat owes one thank-you note, due 2 days after chat_date. note_sent_date NULL means still owed.
CREATE TABLE chats (
    id              INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
    user_id         INTEGER NOT NULL,
    requirement_id  INTEGER,
    person_name     TEXT NOT NULL,
    person_role     TEXT NOT NULL DEFAULT '',
    chat_date       TEXT NOT NULL,
    notes           TEXT NOT NULL DEFAULT '',
    follow_ups      TEXT NOT NULL DEFAULT '',
    note_draft      TEXT NOT NULL,
    note_due_date   TEXT NOT NULL,
    note_sent_date  TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (requirement_id) REFERENCES requirements(id)
);

-- Speeds up finding one user's comps.
CREATE INDEX idx_comps_user              ON comps(user_id);
-- Speeds up finding one comp's requirements.
CREATE INDEX idx_requirements_comp       ON requirements(comp_id);
-- Speeds up finding one template's requirements.
CREATE INDEX idx_template_reqs_template  ON template_requirements(template_id);
-- Speeds up finding one user's unsent thank-you notes.
CREATE INDEX idx_chats_user_sent         ON chats(user_id, note_sent_date);
-- Speeds up finding the chats linked to one requirement.
CREATE INDEX idx_chats_requirement       ON chats(requirement_id);

# Compass Design

This is a technical tour of Compass for a CS50 student who has not seen the
codebase.

## 1. Overview

Compass is a Flask application backed by SQLite. A request enters a route in
`app.py`; the route checks the session and validates submitted values, calls
helpers from `helpers.py` where appropriate, reads or writes `compass.db`
through `cs50.SQL`, and renders a Jinja template. `static/scripts.js` handles
progress-button requests that return JSON instead of a full page.

| File | Responsibility |
|---|---|
| `app.py` | Creates the Flask app, configures filesystem sessions, opens the database, and defines routes. Shared route functions include `get_comp`, `get_chat`, `check_comp_form`, and `check_chat_form`. |
| `helpers.py` | Login decorator, form parsing and validation helpers, comp-progress/status calculations, crunch-week grouping, and the fixed thank-you-note draft. It receives a database object when needed and does not open the database itself. |
| `schema.sql` | Creates the six tables and their indexes. |
| `seed.py` | Rebuilds the database and inserts dated demo data for `demo` and `mentor`, including sample comps, chats, and templates. |
| `templates/*.html` | Jinja pages for login, registration, dashboard, comps, chats, notes, weekly deadlines, and templates. Most extend `layout.html`. |
| `static/scripts.js` | Sends progress changes to `/progress` and updates the requirement, progress bar, and status badge from the JSON response. Also handles delete confirmations. |
| `static/styles.css` | Adds Compass colors and layout on top of Bootstrap. |
| `requirements.txt` | Pins the Python dependency versions used by the project. |

### Request flow and routes

- **Accounts:** `GET/POST /register`, `GET/POST /login`, and `GET /logout`.
- **Dashboard and comps:** `GET /`, `GET/POST /comp/new`, `GET /comp?id=...`,
  `GET/POST /comp/edit`, and `POST /comp/delete`.
- **Weekly deadlines and calendar export:** `GET /week`, `POST /week/done`,
  and `GET /calendar.ics`.
- **Requirements and progress:** `POST /requirement/add`,
  `POST /requirement/delete`, and `POST /progress`. The progress route returns
  JSON for `scripts.js`; it checks the session itself so an expired session
  receives a JSON `401` rather than a redirect page.
- **Coffee chats and notes:** `GET /chats`, `GET/POST /chat/new`,
  `GET/POST /chat/edit`, `POST /chat/delete`, `GET /notes`, and
  `POST /note/sent`.
- **Templates:** `GET /templates`, `GET /template?id=...`,
  `GET/POST /comp/publish`, `POST /template/copy`, and
  `POST /template/delete`.

### Data model

`schema.sql` defines these relationships:

```text
users 1---* comps 1---* requirements
  |                         ^
  +---* chats --------------+  (requirement_id is optional)
  |
  +---* templates 1---* template_requirements
```

`users` stores a unique username and password hash. Each `comps` row belongs
to a user; its `requirements` store either a count goal (`target_count`,
`done_count`) or a deadline (`due_date`, `is_done`). `chats` always belong to
a user and may point to a requirement. They also store chat notes, follow-ups,
and the one thank-you-note draft and its due/sent dates. Templates are public;
`template_requirements` stores their reusable goals. A template deadline is
stored as `day_offset`, not as the publisher's absolute date.

## 2. Key design decisions

### 2.1 Store reusable template deadlines as offsets

**Choice:** `template_requirements.day_offset` records how many days after a
comp's start a deadline falls. `/template/copy` adds that offset to the new
start date.

**Alternatives:** Store the publisher's absolute due date, or publish
requirements without deadlines.

**Why and trade-off:** Offsets preserve the schedule for a later semester or
for a student starting on another date. A deadline tied to a calendar event
does not shift correctly, and the app currently requires users to delete and
re-add a requirement rather than edit it.

### 2.2 Compute progress from requirements instead of storing a percentage

**Choice:** `progress_from_rows` calculates progress from the requirement
rows when needed. Each requirement has equal weight; a count requirement is
capped at its target. `comp_status` compares that percentage with the
percentage of the comp's time that has elapsed.

**Alternatives:** Keep a `percent` column on `comps` and update it after each
change.

**Why and trade-off:** The requirements remain the source of truth, so a
missed update cannot leave a stored percentage stale. This means a few extra
small queries when a page is rendered, which is acceptable for the expected
number of comps and requirements.

### 2.3 Keep a chat and its thank-you note in one row

**Choice:** `chats` stores the conversation notes, optional
`requirement_id`, `note_draft`, `note_due_date`, and `note_sent_date`. A chat
can be unlinked from a requirement; deleting a comp or requirement unlinks
affected chats instead of deleting them.

**Alternatives:** Put notes in a separate table or store chats inside
requirements.

**Why and trade-off:** Each chat has one follow-up note and may not count
toward a requirement, so keeping the note on `chats` avoids an extra
one-to-one table and preserves chats independently. If one chat later needs
multiple follow-ups, the model should be split.

### 2.4 Do counter arithmetic inside SQL and group related writes in transactions

**Choice:** `apply_progress` and chat routes use SQL expressions such as
`done_count = done_count + 1`; multi-step operations such as copying or
deleting records use explicit transactions.

**Alternatives:** Read a count into Python, add or subtract one, and write it
back; perform each step of a multi-row operation separately.

**Why and trade-off:** Doing arithmetic in one `UPDATE` avoids a
read-modify-write race where two quick requests overwrite each other's
increments. Transactions prevent partial chat saves, template copies, and
deletes. Routes re-read updated values when they need to return them, adding
queries but keeping the stored state consistent.

### 2.5 Put ownership checks in database queries

**Choice:** Routes use the session's `user_id` in queries, and shared lookup
functions such as `get_comp` and `get_chat` return a row only when it belongs
to the current user. Database values are passed as `?` parameters.

**Alternatives:** Look up records by ID alone and rely on the page to hide
other users' records, or repeat loosely coordinated checks in templates.

**Why and trade-off:** The ownership rule is enforced at the point where
records are read or changed, including the JSON progress endpoint. This
repeats a `user_id` condition in some queries, but avoids treating an
unpredictable ID as authorization.

### 2.6 Generate note drafts locally with a fixed template

**Choice:** `draft_thank_you` builds a starter from the person's first name
and the first sentence of the student's notes. It does not call an AI API.

**Alternatives:** Send chat notes to an external text-generation service or
leave the user to start from a blank page.

**Why and trade-off:** The fixed draft needs no API key or network request
and keeps private chat notes in the app. It is intentionally generic and
must be reviewed and edited by the student before sending.

### 2.7 Validate most domain rules in Python

**Choice:** `check_comp_form`, `check_chat_form`, and helpers in
`helpers.py` validate dates, lengths, IDs, and counts before writes.
`schema.sql` still provides primary keys, foreign keys, and a unique
username, but does not define `CHECK` constraints or delete cascades.

**Alternatives:** Put all validation and delete behavior in database
constraints, or accept unchecked form values.

**Why and trade-off:** Routes can return field-specific messages and handle
multi-row cleanup explicitly. The trade-off is that rules are enforced by
application paths, not by every possible direct edit to SQLite.

### 2.8 Export deadlines as an iCalendar file

**Choice:** `/calendar.ics` builds a plain-text calendar export from the
current user's unfinished deadline rows. The event fields and text escaping
follow [RFC 5545](https://www.rfc-editor.org/rfc/rfc5545); the response's
`Content-Disposition` header asks the browser to download the file.

**Alternatives:** Require students to enter deadlines into another calendar
manually, or connect Compass to an external calendar service.

**Why and trade-off:** A downloadable file works without an API key or
third-party account. The file is a snapshot, so later changes in Compass do
not update events already imported into another calendar.

## 3. A challenge we overcame

The project pins `cs50==9.5.0`. In that version, after a transaction the
library can stop closing database connections. The symptom described in
`app.py` is that after 15 connections are open, a subsequent database call
can wait 30 seconds and fail.

Claude Code helped us investigate the connection lifecycle and suggested
initializing the database object's cleanup before the first request. We
reviewed that suggestion and kept the small startup query in `app.py`:
`db.execute("SELECT 1")` inside `app.app_context()`. It reads no application
rows; it initializes the library before request handling begins. The
workaround is documented beside the code because it is specific to the
pinned library version.

## 4. Looking back

- If we started over, we would add automated tests for helper functions and
  route/database behavior earlier, especially ownership checks, chat-linked
  counter changes, and multi-step deletes.
- We would make database reset behavior harder to trigger accidentally.
  `seed.py` is useful for a repeatable demo, but it always replaces the
  database.
- With more time, we would add requirement editing and a clear way to export
  or back up a student's data. Requirement editing would need to preserve the
  count/deadline rules already enforced by the current forms.

## 5. AI disclosure

We used generative AI as an aid; it did **not** complete the whole project
autonomously. We used it to explore ideas, debug issues, draft some code, and
explain generated code so we could understand it, change behavior, and
integrate the result. We reviewed and adapted AI-assisted work rather than
submitting an unreviewed one-shot project.

### Tools and representative examples

- **Claude and Claude Code:** Used for feature ideation, code explanations,
  initial drafts of some implementation, and debugging.
- **GitHub Copilot in VS Code:** Used in this documentation revision to map
  the README and design discussion to the supplied CS50 checklist; the
  descriptions were checked against the actual files and routes.

Representative examples:

1. **Feature ideation.** We asked Claude for ideas for a tool to help students
   manage several club comps. It suggested tracking requirements, chats, and
   reusable schedules. We selected and adapted the ideas that fit Compass,
   including count/deadline requirements, Notes Owed, and public templates;
   the suggestions were not treated as a finished product specification.
2. **Debugging the SQL connection issue.** We asked Claude Code to help
   investigate the connection behavior with `cs50==9.5.0`. It explained the
   cleanup timing and proposed a harmless startup query. We reviewed the
   suggestion and adapted it to run inside `app.app_context()` before the
   first request; the workaround is the commented `SELECT 1` block in
   `app.py`.
3. **Understanding and changing generated code.** We asked Claude to explain
   route/helper code it had drafted. Its explanations helped us understand
   validation, ownership checks, and how chat changes affect requirement
   counts, so we could review and modify those behaviors instead of accepting
   the code without understanding it.

### AI-generated portions

Claude Code produced substantial first drafts of code in `app.py`,
`helpers.py`, `schema.sql`, `seed.py`, `templates/*.html`,
`static/scripts.js`, and `static/styles.css`; the code comments mark those
assisted sections. Earlier drafts of the documentation also received AI
assistance. The project team chose the final feature behavior, reviewed and
changed generated code, and integrated the application. This does not mean
that AI independently designed, completed, or submitted the entire project.
The thank-you-note draft created at runtime by `draft_thank_you` is a fixed
string template, not AI-generated text.

# Compass Design

This document explains how Compass works for a fellow CS50 student. It refers to real files, functions, routes and tables.

## Overview

Compass is a Flask app in the style of CS50 Finance.

| File | Responsibility |
|---|---|
| `app.py` | Configures Flask and Flask-Session, opens `compass.db` with `cs50.SQL`, and defines every route: `/register`, `/login`, `/logout`, `/` (dashboard), comp and requirement routes, the JSON route `/progress`, `/chats`, `/notes`, `/templates`, and template publish, copy and delete. Routes validate input, check ownership, run SQL and render templates. A few functions that several routes share, such as `get_comp` and `check_chat_form`, are here too. |
| `helpers.py` | `login_required`, `apology`, validators, `pretty_date`, and the logic functions: `comp_progress` (percent done), `comp_status` ("on track", "behind" or "complete"), `apply_progress` (used by the JSON route), `crunch_weeks` (groups deadlines by the week's Monday, returns weeks with 3+), and `draft_thank_you` (fills a fixed template). |
| `schema.sql` | `CREATE TABLE` and `CREATE INDEX` for `users`, `comps`, `requirements`, `templates`, `template_requirements`, `chats`. |
| `seed.py` | Rebuilds `compass.db` and inserts demo users, comps, chats and templates with dates relative to today. |
| `static/scripts.js` | Click handlers that send progress changes with `fetch` and update the count, bar and badge from the JSON reply; delete confirmations. |
| `static/styles.css` | Harvard color variables (crimson, ivy green, gold) and layout rules on top of Bootstrap. |
| `templates/*.html` | Jinja pages that extend `layout.html`. |

```
 Browser (HTML + Bootstrap + scripts.js)
    |   GET pages / POST forms / fetch JSON
    v
 app.py  (routes, @login_required, session["user_id"])
    |   calls                      |   db.execute("... ?", ...)
    v                              v
 helpers.py                     compass.db (SQLite)
 comp_progress, comp_status,    users -> comps -> requirements
 apply_progress, crunch_weeks,  users -> chats (note fields) -> requirements (optional)
 draft_thank_you                users -> templates -> template_requirements
```

## Key design decisions

### 1. Template due dates stored as `day_offset`, not absolute dates
**What:** `template_requirements` stores `day_offset` (days after the comp's start). Copying loops over the template's requirements and inserts each one with `due_date = start_date + timedelta(days=day_offset)`, all inside one transaction.
**Alternatives:** Store absolute dates from the publisher's comp; store no dates.
**Why:** Comps repeat every semester. Last fall's dates would all be in the past for someone copying this spring. Offsets keep the shape of the comp ("deliverable due 3 weeks in") for any start date.
**Tradeoffs:** A deadline tied to a fixed date (like the day before break) lands on the wrong day. Compass cannot edit a requirement, so the user must delete it and add it again.

### 2. Progress computed on the fly in `comp_progress()`, not stored
**What:** There is no `percent` column. `comp_progress` computes percent done from a comp's requirements each time a page loads; `comp_status` compares it with the fraction of time elapsed.
**Alternatives:** A `percent` column on `comps` updated whenever a requirement changes.
**Why:** A stored percent is derived data that goes stale if any update path forgets to recompute it. Computing it keeps one source of truth, the `requirements` rows.
**Tradeoffs:** A little more work per page load, which is tiny with a few comps of under 20 requirements each.

### 3. Thank-you note fields on `chats`, not a separate notes table
**What:** Each chat row holds `note_draft`, `note_due_date` (chat date plus 2 days) and `note_sent_date` (NULL until "Mark sent"). The Notes Owed page is `SELECT ... FROM chats WHERE user_id = ? AND note_sent_date IS NULL ORDER BY note_due_date`.
**Alternatives:** A separate notes table with a foreign key to `chats`.
**Why:** Every chat has exactly one note, so a one-to-one table adds an extra `INSERT`, a join on every list, and an extra delete step without storing anything new. Columns keep the schema at 6 tables and make each query simpler. Storing `note_sent_date` instead of a 0/1 flag also records when it was sent.
**Tradeoffs:** The `chats` table mixes the conversation and its follow-up. If a chat ever needed several notes, a separate table would be needed.

### 4. Atomic `done_count` increments instead of read-modify-write
**What:** Progress changes run `UPDATE requirements SET done_count = done_count + 1 WHERE id = ?` (and `- 1 ... AND done_count > 0` to undo). Template copies use `copy_count = copy_count + 1` the same way.
**Alternatives:** `SELECT` the value, add 1 in Python, then `UPDATE` with the new number.
**Why:** This is the race condition from Week 7. Two fast "+" clicks, or a click and a chat save, could both read 2 and both write 3, losing one. Doing the math inside one SQL statement avoids that.
**Tradeoffs:** The route must re-select the row to return the new value, one extra query.

### 5. Validation and deletes in Python, not in the schema
**What:** `schema.sql` has no CHECK constraints and no ON DELETE rules. Routes validate every value (kind is "count" or "deadline", counts are positive integers, dates parse with `datetime.strptime`). Delete routes unlink or delete child rows first, then the parent, inside `BEGIN TRANSACTION` / `COMMIT`. Deleting a comp sets `requirement_id = NULL` on its linked chats, so chat records survive.
**Alternatives:** CHECK constraints and `ON DELETE CASCADE` / `SET NULL` in the schema.
**Why:** Every rule is in Python that we can read and test (the routes, and functions such as `check_comp_form`), so the user sees a friendly flash message. The transaction makes each multi-step delete all-or-nothing.
**Tradeoffs:** Anyone who edits the database by hand with `sqlite3` can insert bad values, and every delete route must remember the right order.

### 6. Fixed f-string draft instead of an AI API
**What:** `draft_thank_you(person_name, notes)` fills a fixed template: "Hi {first name}, Thank you so much for taking the time to chat with me. One thing that really stuck with me: {first sentence of notes}. ..."
**Alternatives:** Call an AI API to write each note.
**Why:** No API key or cost, predictable output, and private chat notes never leave the app. A thank-you note should be in the student's voice anyway; the draft is only a start.
**Tradeoffs:** Drafts are generic and the user must edit them.

[Before submitting: check each decision against the code, rewrite it in your own words, keep at least 3, and delete this line.]

## A challenge we overcame

[Write this section yourselves about a real bug, then delete this line. If you use the cs50 connection bug (see the `SELECT 1` comment in `app.py`), say that Claude Code found and fixed it, and describe only what you did.]

**Symptom:** [what you saw]
**How we found the cause:** [steps]
**Fix:** [file, function, change]

## Looking back

- [What would you do differently if you started over? For example, a choice in `schema.sql`.]
- [What feature would you add next, and how would it fit the current tables?]
- [What did testing with a second account teach you?]

## AI disclosure

We used AI tools on this project, as the course allows with disclosure.

- **Claude (claude.ai):** brainstorming, refining the proposal, and planning features and the database schema.
- **Claude Code:** generated substantial portions of the code from our written specification, including `schema.sql`, `seed.py`, `helpers.py`, `app.py`, the templates, `static/scripts.js` and `static/styles.css`. Some parts are adapted from CS50 Finance, as noted in the code. It also drafted `README.md` and this document, ran automated tests, and found and fixed a connection bug in version 9.5.0 of the `cs50` library (explained in the comment above `SELECT 1` in `app.py`). Comments in the code mark the generated parts.
- **Our own review:** [describe only what each of you really ran, tested, read and changed]

Representative examples:

1. **What we asked:** [for example, "Write `crunch_weeks` that groups deadlines by week and returns weeks with 3 or more."]
   **What we got:** [short description]
   **What we did:** [used as-is / modified / rejected] **because** [reason].
2. **What we asked:** [ ]
   **What we got:** [ ]
   **What we did:** [ ] **because** [ ].
3. **What we asked:** [ ]
   **What we got:** [ ]
   **What we did:** [ ] **because** [ ].

**Substantially AI-generated parts:**
- All the code files listed under Claude Code above. [Update this if you rewrite any part.]

**Parts we wrote or substantially changed ourselves:**
- [ ]

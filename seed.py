# The following script was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].

# Rebuilds compass.db from schema.sql and adds the demo data.
# It adds users, comps, requirements, chats and public templates.
# Every date is relative to today, so the demo always looks right.

from datetime import date, timedelta

from cs50 import SQL
from werkzeug.security import generate_password_hash

from helpers import draft_thank_you


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def reset_database():
    """Empty compass.db and create every table and index again.

    Inputs: none (reads the file schema.sql).
    Returns: the open cs50 SQL database.
    """
    # Opening a file with "w" creates it, or erases everything in it if it exists.
    # We do this first because SQL() needs the file to exist already.
    open("compass.db", "w").close()
    db = SQL("sqlite:///compass.db")

    with open("schema.sql", "r") as file:
        schema = file.read()

    # The cs50 library runs one statement per call, so split the file on ";".
    # This is why no comment in schema.sql may contain a semicolon.
    for statement in schema.split(";"):
        # Skip the blank text after the last semicolon
        if statement.strip() != "":
            # Create one table or index, exactly as written in schema.sql
            db.execute(statement)

    return db


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def add_user(db, username, password):
    """Add one account, storing a hash instead of the password.

    Inputs: db (cs50 SQL database), username (str, lowercase), password (str).
    Returns: the new user's id (int).
    """
    # Add one row to users. After an INSERT, db.execute returns the new row's id.
    return db.execute(
        "INSERT INTO users (username, hash) VALUES (?, ?)",
        username, generate_password_hash(password))


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def add_comp(db, user_id, name, club, start, end):
    """Add one comp.

    Inputs: db (cs50 SQL database), user_id (int), name and club (str), start and end (dates).
    Returns: the new comp's id (int).
    """
    # Add one row to comps and return its id
    return db.execute(
        "INSERT INTO comps (user_id, name, club, start_date, end_date) VALUES (?, ?, ?, ?, ?)",
        user_id, name, club, start.isoformat(), end.isoformat())


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def add_count(db, comp_id, title, target_count, done_count):
    """Add one count requirement, such as "attend 4 events".

    Inputs: db (cs50 SQL database), comp_id (int), title (str),
            target_count and done_count (int).
    Returns: the new requirement's id (int).
    """
    # Add one count requirement. due_date is left out, so it is NULL.
    return db.execute(
        "INSERT INTO requirements (comp_id, title, kind, target_count, done_count) "
        "VALUES (?, ?, 'count', ?, ?)", comp_id, title, target_count, done_count)


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def add_deadline(db, comp_id, title, due, is_done):
    """Add one deadline requirement.

    Inputs: db (cs50 SQL database), comp_id (int), title (str), due (date), is_done (0 or 1).
    Returns: the new requirement's id (int).
    """
    # Add one deadline requirement. target_count is left out, so it is NULL.
    return db.execute(
        "INSERT INTO requirements (comp_id, title, kind, due_date, is_done) "
        "VALUES (?, ?, 'deadline', ?, ?)", comp_id, title, due.isoformat(), is_done)


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def add_chat(db, user_id, requirement_id, name, role, chat_date, notes, sent_date):
    """Add one coffee chat and its thank-you note. Does not change done_count.

    Inputs: db (cs50 SQL database), user_id (int), requirement_id (int or None),
            name, role and notes (str), chat_date (date),
            sent_date (str "YYYY-MM-DD", or None if the note is still owed).
    Returns: the new chat's id (int).
    """
    # Same rules as chat_new in app.py: due 2 days later, with a starter draft
    note_due_date = (chat_date + timedelta(days=2)).isoformat()
    note_draft = draft_thank_you(name, notes)

    # Add one chat, including its thank-you note
    return db.execute(
        "INSERT INTO chats (user_id, requirement_id, person_name, person_role, chat_date, notes, "
        "note_draft, note_due_date, note_sent_date) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        user_id, requirement_id, name, role, chat_date.isoformat(), notes,
        note_draft, note_due_date, sent_date)


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def add_template(db, user_id, name, club, duration_days, copy_count, description):
    """Add one public template, without its requirements.

    Inputs: db (cs50 SQL database), user_id (int, the author), name, club and description (str),
            duration_days and copy_count (int).
    Returns: the new template's id (int).
    """
    # Add one row to templates and return its id
    return db.execute(
        "INSERT INTO templates (user_id, name, club, description, duration_days, copy_count) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        user_id, name, club, description, duration_days, copy_count)


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def add_template_requirement(db, template_id, title, kind, target_count, day_offset):
    """Add one requirement to a template.

    Inputs: db (cs50 SQL database), template_id (int), title (str),
            kind (str: "count" or "deadline"), target_count (int, or None for a deadline),
            day_offset (int, days after the start, or None for a count).
    Returns: the new template requirement's id (int).
    """
    # Add one row to template_requirements. None is stored as NULL.
    return db.execute(
        "INSERT INTO template_requirements (template_id, title, kind, target_count, day_offset) "
        "VALUES (?, ?, ?, ?, ?)", template_id, title, kind, target_count, day_offset)


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def main():
    """Reset the database and add the demo data.

    Inputs: none.
    Returns: nothing. Prints how to log in.
    """
    db = reset_database()

    today = date.today()
    # weekday() is 0 for Monday, so this is always 1 to 7 days ahead
    nm = today + timedelta(days=7 - today.weekday())       # next Monday

    # demo is the account graders use. mentor is only the author of the sample templates.
    demo_id = add_user(db, "demo", "compass50")
    mentor_id = add_user(db, "mentor", "compass50")

    # Comp 1: 50% done, which is on track
    analyst_id = add_comp(db, demo_id, "Analyst Comp", "Riverside Investment Club",
                          nm - timedelta(days=21), nm + timedelta(days=20))
    add_count(db, analyst_id, "Attend info sessions", 4, 4)
    # 2 done, to match the 2 linked chats below
    coffee_id = add_count(db, analyst_id, "Coffee chats with members", 2, 2)
    add_deadline(db, analyst_id, "Intro accounting quiz", nm - timedelta(days=12), 1)
    add_deadline(db, analyst_id, "Stock pitch draft", nm + timedelta(days=1), 0)
    add_deadline(db, analyst_id, "Valuation model", nm + timedelta(days=3), 0)
    add_deadline(db, analyst_id, "Final stock pitch", nm + timedelta(days=19), 0)

    # Comp 2: 9% done, which is behind. Article 1 is overdue.
    writing_id = add_comp(db, demo_id, "Writing Comp", "The Campus Ledger (student newspaper)",
                          nm - timedelta(days=14), nm + timedelta(days=27))
    add_count(db, writing_id, "Pitch story ideas", 5, 1)
    add_count(db, writing_id, "Attend weekly meetings", 4, 1)
    add_deadline(db, writing_id, "Article 1 filed", nm - timedelta(days=9), 0)
    add_deadline(db, writing_id, "Article 2 filed", nm + timedelta(days=2), 0)
    add_deadline(db, writing_id, "Final portfolio review", nm + timedelta(days=27), 0)

    # Chats: one note is sent, one is due tomorrow and one is overdue
    add_chat(db, demo_id, coffee_id, "Jordan Lee", "Club VP", today - timedelta(days=6),
             "She explained how the club picks stocks for the fund. "
             "Suggested I read two 10-Ks before the pitch.",
             (today - timedelta(days=5)).isoformat())
    add_chat(db, demo_id, coffee_id, "Priya Shah", "Senior analyst", today - timedelta(days=1),
             "We talked about building a simple DCF in Excel. "
             "She said she would review my model.", None)
    add_chat(db, demo_id, None, "Sam Rivera", "Managing editor", today - timedelta(days=3),
             "He said the best pitches start with a person, not a topic.", None)

    # Public templates by mentor, so demo sees them as someone else's
    consulting_id = add_template(db, mentor_id, "Generic Consulting Club Comp",
                                 "Consulting Club", 35, 7,
                                 "Five-week comp with workshops, member chats and a group case.")
    add_template_requirement(db, consulting_id, "Attend case workshops", "count", 3, None)
    add_template_requirement(db, consulting_id, "Coffee chats with members", "count", 4, None)
    add_template_requirement(db, consulting_id, "Case interview practice", "deadline", None, 14)
    add_template_requirement(db, consulting_id, "Group case deliverable", "deadline", None, 28)
    add_template_requirement(db, consulting_id, "Final presentation", "deadline", None, 34)

    newspaper_id = add_template(db, mentor_id, "Student Newspaper Writing Comp",
                                "Student Newspaper", 42, 4,
                                "Six weeks of pitching and filing stories with an editor.")
    add_template_requirement(db, newspaper_id, "Pitch story ideas", "count", 6, None)
    add_template_requirement(db, newspaper_id, "Attend weekly meetings", "count", 5, None)
    add_template_requirement(db, newspaper_id, "Article 1 filed", "deadline", None, 10)
    add_template_requirement(db, newspaper_id, "Article 2 filed", "deadline", None, 24)
    add_template_requirement(db, newspaper_id, "Article 3 filed", "deadline", None, 38)

    finance_id = add_template(db, mentor_id, "Finance Club Analyst Comp", "Finance Club", 35, 5,
                              "Speaker events, an accounting quiz and a stock pitch.")
    add_template_requirement(db, finance_id, "Attend speaker events", "count", 4, None)
    add_template_requirement(db, finance_id, "Coffee chats with members", "count", 3, None)
    add_template_requirement(db, finance_id, "Accounting quiz", "deadline", None, 7)
    add_template_requirement(db, finance_id, "Stock pitch draft", "deadline", None, 21)
    add_template_requirement(db, finance_id, "Final stock pitch", "deadline", None, 33)

    print("Done. Log in as demo / compass50. Run: flask run")


main()

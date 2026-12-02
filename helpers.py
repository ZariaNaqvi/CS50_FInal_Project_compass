# Helper functions for Compass.
# This file never opens the database. Functions that need it take db as their first input.

from datetime import date, datetime, timedelta
from functools import wraps

from flask import redirect, render_template, session

# One CSS class per status, used for both the progress bar and the badge (colors in styles.css).
STATUS_CLASSES = {
    "on track": "status-on-track",
    "behind":   "status-behind",
    "complete": "status-complete",
}


# Adapted from CS50 Finance (helpers.py)
def login_required(f):
    """Decorate a route so that only logged-in users can open it.

    Inputs: f (the route function).
    Returns: a new function that redirects to /login, or runs f if someone is logged in.
    """

    # wraps keeps the route's own name, which Flask needs to tell routes apart
    @wraps(f)
    def decorated_function(*args, **kwargs):
        """Check the session, then run the route.

        Inputs: whatever the route takes.
        Returns: a redirect to /login, or the route's own result.
        """
        if session.get("user_id") is None:
            return redirect("/login")
        return f(*args, **kwargs)

    return decorated_function


# Adapted from CS50 Finance (helpers.py), without the meme image
def apology(message, code=400):
    """Show an error page.

    Inputs: message (str), code (int, the HTTP status code).
    Returns: the rendered apology.html and the status code.
    """
    return render_template("apology.html", code=code, message=message), code


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def validate_date(s):
    """Turn "YYYY-MM-DD" text into a date.

    Inputs: s (str or None).
    Returns: a date, or None if s is not a real date.
    """
    try:
        # (s or "") turns a missing form field (None) into empty text, so strip() works
        return datetime.strptime((s or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def parse_positive_int(s, maximum=100):
    """Turn text into a whole number from 1 to maximum.

    Inputs: s (str or None), maximum (int).
    Returns: an int, or None if s is not a whole number in that range.
    """
    # int() raises ValueError for text such as "", "abc" or "2.5"
    try:
        n = int(s or "")
    except ValueError:
        return None
    if n < 1 or n > maximum:
        return None
    return n


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def parse_id(s):
    """Turn an id from a URL or form into a number.

    Inputs: s (str or None).
    Returns: an int, or None if s cannot be an id.
    """
    # The maximum is far more rows than we need. A much larger number would not fit in SQLite.
    return parse_positive_int(s, 2147483647)


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def clean_text(s, max_len, required=True):
    """Remove spaces from both ends of some text and check its length.

    Inputs: s (str or None), max_len (int), required (bool, whether empty text is an error).
    Returns: the cleaned str, or None if it is not valid.
    """
    text = (s or "").strip()
    if required and text == "":
        return None
    if len(text) > max_len:
        return None
    return text


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def progress_from_rows(rows):
    """Work out percent complete. Every requirement counts equally.

    Inputs: rows (list of requirement dicts).
    Returns: a float from 0.0 to 100.0.
    """
    # Avoid dividing by zero when there are no requirements
    if len(rows) == 0:
        return 0.0
    total = 0.0
    for r in rows:
        if r["kind"] == "count":
            # min(..., 1) stops extra work, such as 5 / 4, from counting as more than 100%
            total += min(r["done_count"] / r["target_count"], 1)
        elif r["is_done"] == 1:
            total += 1
    return total / len(rows) * 100


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def comp_progress(db, comp_id):
    """Work out percent complete for one comp. The caller has already checked who owns it.

    Inputs: db (cs50 SQL database), comp_id (int).
    Returns: a float from 0.0 to 100.0.
    """
    # Read only the columns needed to work out this comp's progress
    rows = db.execute(
        "SELECT kind, done_count, target_count, is_done FROM requirements WHERE comp_id = ?", comp_id)
    return progress_from_rows(rows)


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def time_elapsed_percent(start, end, today):
    """Work out how much of a comp's time has passed.

    Inputs: start, end and today (dates).
    Returns: a float from 0.0 to 100.0.
    """
    # These two checks also prevent dividing by zero when start and end are the same day
    if today <= start:
        return 0.0
    if today >= end:
        return 100.0
    return (today - start).days / (end - start).days * 100


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def comp_status(db, comp, percent=None, today=None):
    """Compare work done with time passed.

    Inputs: db (cs50 SQL database), comp (dict with id, start_date and end_date),
            percent (float, worked out here if missing), today (date, the real today if missing).
    Returns: "complete", "on track" or "behind".
    """
    if percent is None:
        percent = comp_progress(db, comp["id"])
    if today is None:
        today = date.today()
    if percent >= 100:
        return "complete"
    elapsed = time_elapsed_percent(
        validate_date(comp["start_date"]), validate_date(comp["end_date"]), today)
    if percent >= elapsed:
        return "on track"
    return "behind"


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def apply_progress(db, req_id, user_id, action):
    """Apply +1, -1 or a done/not done switch to one requirement the user owns.

    Inputs: db (cs50 SQL database), req_id (int), user_id (int),
            action (str: "increment", "decrement" or "toggle").
    Returns: a dict to send as JSON, None if not found, or "wrong kind".
    """
    # Ownership check: find the requirement only if its comp belongs to this user
    rows = db.execute(
        "SELECT requirements.* FROM requirements JOIN comps ON requirements.comp_id = comps.id "
        "WHERE requirements.id = ? AND comps.user_id = ?", req_id, user_id)
    if len(rows) != 1:
        return None
    req = rows[0]

    # Each UPDATE does the arithmetic inside SQL, so two quick clicks cannot overwrite each other
    if action == "increment" and req["kind"] == "count":
        # Add 1 to the count
        db.execute("UPDATE requirements SET done_count = done_count + 1 WHERE id = ?", req_id)
    elif action == "decrement" and req["kind"] == "count":
        # Subtract 1, but never go below 0
        db.execute(
            "UPDATE requirements SET done_count = done_count - 1 WHERE id = ? AND done_count > 0",
            req_id)
    elif action == "toggle" and req["kind"] == "deadline":
        # Switch between 0 and 1, because 1 - 0 is 1 and 1 - 1 is 0
        db.execute("UPDATE requirements SET is_done = 1 - is_done WHERE id = ?", req_id)
    else:
        return "wrong kind"

    # Read the requirement again to get its new values
    req = db.execute("SELECT * FROM requirements WHERE id = ?", req_id)[0]
    # Read its comp, because the status depends on the comp's dates
    comp = db.execute("SELECT * FROM comps WHERE id = ?", req["comp_id"])[0]
    percent = comp_progress(db, comp["id"])
    status = comp_status(db, comp, percent)
    return {
        "ok": True,
        "requirement_id": req["id"],
        "kind": req["kind"],
        "done_count": req["done_count"],
        "target_count": req["target_count"],
        "is_done": req["is_done"],
        "comp_id": comp["id"],
        "percent": round(percent),
        "status": status,
        "status_class": STATUS_CLASSES[status],
    }


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def crunch_weeks(db, user_id, threshold=3):
    """Find weeks (Monday to Sunday) with many unfinished deadlines, across all comps.

    Inputs: db (cs50 SQL database), user_id (int), threshold (int, how many make a crunch).
    Returns: a list of dicts with week_start (str), count (int) and items (list of dicts with
             date, title and comp_name), earliest week first.
    """
    # Read this user's unfinished deadlines from today on, earliest first.
    # comps.user_id = ? is the ownership check.
    rows = db.execute(
        "SELECT requirements.title, requirements.due_date, comps.name AS comp_name "
        "FROM requirements JOIN comps ON requirements.comp_id = comps.id "
        "WHERE comps.user_id = ? AND requirements.kind = 'deadline' "
        "AND requirements.is_done = 0 AND requirements.due_date >= ? "
        "ORDER BY requirements.due_date, requirements.id", user_id, date.today().isoformat())

    # A dict is a hash table. Each key is a week's Monday, and each value is that week's deadlines.
    # We look at each deadline once, so grouping them is O(n).
    groups = {}
    for r in rows:
        due = validate_date(r["due_date"])
        # weekday() is 0 for Monday and 6 for Sunday, so this goes back to that week's Monday.
        # The key is a full date, so weeks in different years never mix.
        monday = (due - timedelta(days=due.weekday())).isoformat()
        if monday not in groups:
            groups[monday] = []
        groups[monday].append(
            {"date": r["due_date"], "title": r["title"], "comp_name": r["comp_name"]})

    # Keep only the busy weeks. A dict keeps the order its keys were added in, and SQL sorted
    # the deadlines by date, so the weeks are already in order too.
    weeks = []
    for monday in groups:
        items = groups[monday]
        if len(items) >= threshold:
            weeks.append({"week_start": monday, "count": len(items), "items": items})
    return weeks


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def draft_thank_you(person_name, notes):
    """Write a starter thank-you note by filling in a fixed message. No AI is used.

    Inputs: person_name (str), notes (str, the chat notes, which may be empty).
    Returns: the draft (str).
    """
    name = person_name.strip()
    first_name = "there"
    if name != "":
        first_name = name.split()[0]

    # Copy characters until the end of the first sentence
    highlight = ""
    for c in (notes or "").strip():
        if c in ".!?":
            break
        highlight += c
    highlight = highlight.strip()

    # Shorten a long sentence to 120 characters, including the "..."
    if len(highlight) > 120:
        highlight = highlight[:117].strip() + "..."

    if highlight != "":
        specific = f"One thing that really stuck with me: {highlight}."
    else:
        specific = "I really appreciated your advice and perspective."

    # [Your name] stays in the draft on purpose. The user replaces it before sending.
    return (f"Hi {first_name},\n\n"
            f"Thank you so much for taking the time to chat with me. {specific} "
            f"It gave me a much clearer picture of the club and how I can contribute.\n\n"
            f"I hope we can stay in touch. Thanks again!\n\n"
            f"Best,\n[Your name]")


# The following function was generated with the help of Claude Code and then
# reviewed/modified by [names] to [describe what was changed, or "verify behavior"].
def pretty_date(value):
    """Format a date for people to read. Used in templates as a Jinja filter, like usd in Finance.

    Inputs: value (str, "YYYY-MM-DD").
    Returns: text such as "Mon Dec 1".
    """
    d = datetime.strptime(value, "%Y-%m-%d")
    # %a is the short weekday and %b the short month. str(d.day) avoids "Dec 01".
    return d.strftime("%a %b ") + str(d.day)

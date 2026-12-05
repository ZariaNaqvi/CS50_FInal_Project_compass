# Compass: keeps track of club comps, their requirements and coffee chats.
# This file sets up Flask and contains every route.

from datetime import date, timedelta

from cs50 import SQL
from flask import Flask, flash, jsonify, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import (apology, apply_progress, clean_text, comp_progress, comp_status,
                     crunch_weeks, draft_thank_you, login_required, parse_id, parse_positive_int, pretty_date,
                     STATUS_CLASSES, validate_date)

# Configure application
app = Flask(__name__)

# Flask filter registration lets Jinja templates format dates:
# https://flask.palletsprojects.com/en/stable/templating/#registering-filters
app.jinja_env.filters["pretty_date"] = pretty_date

# This filesystem-session setup follows CS50's login example:
# https://github.com/cs50/lectures/tree/2026/fall/9/src9/login
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Open the database that seed.py creates
db = SQL("sqlite:///compass.db")

# Claude Code helped diagnose this connection issue; the project team reviewed and retained the workaround.
# This works around a bug in version 9.5.0 of the cs50 library. After a transaction, it stops
# closing its database connections. Once 15 are open, the next one waits 30 seconds and fails.
# The library can close its connection after every request, but only if its first query runs
# before the first request. The CS50 SQL connection logic is at:
# https://github.com/cs50/python-cs50/blob/v9.5.0/src/cs50/sql.py
# Flask app contexts make the application available before a request:
# https://flask.palletsprojects.com/en/stable/appcontext/
with app.app_context():
    # Read nothing from our tables. This only makes the library set up its cleanup.
    db.execute("SELECT 1")


# CS50 Finance uses this after-request hook to prevent cached pages:
# https://cs50.harvard.edu/college/2026/fall/psets/9/finance/
@app.after_request
def after_request(response):
    """Tell the browser not to save pages, so it always shows current data.

    Inputs: response (the Flask response about to be sent).
    Returns: the same response with three more headers.
    """
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


# ---------- Functions that several routes share ----------

# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
def get_comp(comp_id):
    """Find one comp, but only if the logged-in user owns it.

    Inputs: comp_id (int, or None if the id was not valid).
    Returns: the comp (dict), or None.
    """
    # Ownership check: user_id = ? means another user's comp is never found.
    # If comp_id is None, "id = NULL" matches no rows, so this still returns None.
    rows = db.execute(
        "SELECT * FROM comps WHERE id = ? AND user_id = ?", comp_id, session["user_id"])
    if len(rows) != 1:
        return None
    return rows[0]


# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
def get_chat(chat_id):
    """Find one chat, but only if the logged-in user owns it.

    Inputs: chat_id (int, or None if the id was not valid).
    Returns: the chat (dict), or None.
    """
    # Ownership check: user_id = ? means another user's chat is never found
    rows = db.execute(
        "SELECT * FROM chats WHERE id = ? AND user_id = ?", chat_id, session["user_id"])
    if len(rows) != 1:
        return None
    return rows[0]


# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
def add_status(comp):
    """Add percent, status and status_class to a comp, ready for its progress bar.

    Inputs: comp (dict from the comps table).
    Returns: nothing. It changes comp itself.
    """
    percent = comp_progress(db, comp["id"])
    comp["status"] = comp_status(db, comp, percent)
    comp["status_class"] = STATUS_CLASSES[comp["status"]]
    # Round only for display. The status above uses the exact percent.
    comp["percent"] = round(percent)


# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
def read_comp_form():
    """Read the comp form exactly as typed, so we can show it again after a mistake.

    Inputs: none (reads request.form).
    Returns: a dict of text values.
    """
    return {
        "id": request.form.get("id"),
        "name": request.form.get("name", ""),
        "club": request.form.get("club", ""),
        "start_date": request.form.get("start_date", ""),
        "end_date": request.form.get("end_date", ""),
    }


# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
def check_comp_form(form):
    """Check the comp form. The server must check, because users can change the page's HTML.

    Inputs: form (dict from read_comp_form).
    Returns: an error message (str), or None if everything is valid.
    """
    if clean_text(form["name"], 80) is None:
        return "Name must be 1 to 80 characters."
    if clean_text(form["club"], 80) is None:
        return "Club must be 1 to 80 characters."

    start = validate_date(form["start_date"])
    end = validate_date(form["end_date"])
    if start is None or end is None:
        return "Enter valid start and end dates."
    if end < start:
        return "End date cannot be before start date."
    if (end - start).days > 366:
        return "A comp cannot last more than 366 days."
    return None


# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
def get_count_requirements():
    """List the count requirements a chat can be linked to.

    Inputs: none (uses the logged-in user).
    Returns: a list of dicts with id, title and comp_name.
    """
    # Read this user's count requirements and their comps' names, for the dropdown
    return db.execute(
        "SELECT requirements.id, requirements.title, comps.name AS comp_name "
        "FROM requirements JOIN comps ON requirements.comp_id = comps.id "
        "WHERE comps.user_id = ? AND requirements.kind = 'count' "
        "ORDER BY comps.name, requirements.id", session["user_id"])


# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
def read_chat_form():
    """Read the chat form exactly as typed, so we can show it again after a mistake.

    Inputs: none (reads request.form).
    Returns: a dict of text values. requirement_id becomes an int if it is a valid number.
    """
    form = {
        "id": request.form.get("id"),
        "person_name": request.form.get("person_name", ""),
        "person_role": request.form.get("person_role", ""),
        "chat_date": request.form.get("chat_date", ""),
        "notes": request.form.get("notes", ""),
        "follow_ups": request.form.get("follow_ups", ""),
        "requirement_id": request.form.get("requirement_id", ""),
        # Only the edit form has this field
        "note_draft": request.form.get("note_draft", ""),
    }

    # Blank means "Not linked", which the database stores as NULL (None in Python).
    # Text that is not a number stays as text, so check_chat_form can reject it.
    if form["requirement_id"] == "":
        form["requirement_id"] = None
    elif parse_id(form["requirement_id"]) is not None:
        form["requirement_id"] = parse_id(form["requirement_id"])
    return form


# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
def check_chat_form(form):
    """Check the chat form, including who owns the linked requirement.

    Inputs: form (dict from read_chat_form).
    Returns: an error message (str), or None if everything is valid.
    """
    if clean_text(form["person_name"], 80) is None:
        return "Person's name must be 1 to 80 characters."
    if clean_text(form["person_role"], 80, required=False) is None:
        return "Role must be at most 80 characters."

    chat_date = validate_date(form["chat_date"])
    if chat_date is None:
        return "Enter a valid chat date."
    if chat_date > date.today():
        return "Chat date cannot be in the future."

    if clean_text(form["notes"], 2000, required=False) is None:
        return "Notes must be at most 2000 characters."
    if clean_text(form["follow_ups"], 1000, required=False) is None:
        return "Follow-ups must be at most 1000 characters."

    if form["requirement_id"] is not None:
        # Ownership check: the requirement must be a count in one of this user's comps
        rows = db.execute(
            "SELECT requirements.id FROM requirements JOIN comps ON requirements.comp_id = comps.id "
            "WHERE requirements.id = ? AND comps.user_id = ? AND requirements.kind = 'count'",
            form["requirement_id"], session["user_id"])
        if len(rows) != 1:
            return "Choose one of your own count requirements."
    return None


# ---------- Accounts ----------

# /register (GET, POST): GET shows the sign-up form. POST creates the account,
# logs the user in and shows their empty dashboard.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/register", methods=["GET", "POST"])
def register():
    """Create an account.

    Inputs: form fields username, password and confirmation.
    Returns: register.html, or a redirect to /.
    """
    if request.method == "GET":
        return render_template("register.html")

    username = request.form.get("username", "")
    password = request.form.get("password", "")
    confirmation = request.form.get("confirmation", "")

    # Check the length and allowed characters with a simple loop.
    allowed_characters = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"
    valid_username = 3 <= len(username) <= 30
    for character in username:
        if character not in allowed_characters:
            valid_username = False
            break
    if not valid_username:
        flash("Username must be 3 to 30 letters, numbers or underscores.", "danger")
        return render_template("register.html")
    if len(password) < 8:
        flash("Password must be at least 8 characters.", "danger")
        return render_template("register.html")
    if password != confirmation:
        flash("Passwords do not match.", "danger")
        return render_template("register.html")

    # Store usernames in lowercase, so Demo and demo are the same account
    username = username.lower()

    # Check whether the username is taken, to show a friendly message
    rows = db.execute("SELECT id FROM users WHERE username = ?", username)
    if len(rows) > 0:
        flash("That username is taken.", "danger")
        return render_template("register.html")

    try:
        # Explicit PBKDF2 works on Python versions without hashlib.scrypt:
        # https://werkzeug.palletsprojects.com/en/stable/utils/#werkzeug.security.generate_password_hash
        user_id = db.execute(
            "INSERT INTO users (username, hash) VALUES (?, ?)",
            username, generate_password_hash(password, method="pbkdf2:sha256"))
    except ValueError:
        # Someone took the name after our check, so the UNIQUE rule rejected this INSERT
        flash("That username is taken.", "danger")
        return render_template("register.html")

    # Forget any earlier login, then log in as the new user
    session.clear()
    session["user_id"] = user_id
    session["username"] = username
    flash("Welcome to Compass!", "success")
    return redirect("/")


# /login (GET, POST): GET shows the login form. POST checks the username and
# password, then shows the dashboard.
# CS50 Finance demonstrates password-hash login and session handling:
# https://cs50.harvard.edu/college/2026/fall/psets/9/finance/
@app.route("/login", methods=["GET", "POST"])
def login():
    """Log the user in.

    Inputs: form fields username and password.
    Returns: login.html, or a redirect to /.
    """
    # Forget any user who was already logged in
    session.clear()

    if request.method == "GET":
        return render_template("login.html")

    username = request.form.get("username", "").lower()
    password = request.form.get("password", "")

    # Find the account with this username
    rows = db.execute("SELECT * FROM users WHERE username = ?", username)

    # Use one message for both mistakes, so nobody can find out which usernames exist
    if len(rows) != 1 or not check_password_hash(rows[0]["hash"], password):
        flash("Invalid username or password", "danger")
        return render_template("login.html")

    # Remember who is logged in
    session["user_id"] = rows[0]["id"]
    session["username"] = rows[0]["username"]
    return redirect("/")


# /logout (GET): logs the user out and shows the login page.
# CS50 Finance demonstrates clearing the session when logging out:
# https://cs50.harvard.edu/college/2026/fall/psets/9/finance/
@app.route("/logout")
def logout():
    """Log the user out.

    Inputs: none.
    Returns: a redirect to /login.
    """
    session.clear()
    return redirect("/login")


# ---------- Dashboard ----------

# / (GET): shows a card for each of the user's comps, or an empty page with two buttons.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/")
@login_required
def index():
    """Show the dashboard.

    Inputs: none (uses the logged-in user).
    Returns: index.html.
    """
    today = date.today()

    # Read only this user's comps, with the one that ends first at the top
    comps = db.execute(
        "SELECT * FROM comps WHERE user_id = ? ORDER BY end_date, id", session["user_id"])

    for comp in comps:
        add_status(comp)
        comp["days_left"] = (validate_date(comp["end_date"]) - today).days

        # Find this comp's earliest unfinished deadline, which may be overdue
        rows = db.execute(
            "SELECT title, due_date FROM requirements "
            "WHERE comp_id = ? AND kind = 'deadline' AND is_done = 0 "
            "ORDER BY due_date, id LIMIT 1", comp["id"])
        comp["next_deadline"] = None
        if len(rows) == 1:
            comp["next_deadline"] = rows[0]

    # Count this user's thank-you notes that haven't been sent
    rows = db.execute(
        "SELECT COUNT(*) AS n FROM chats WHERE user_id = ? AND note_sent_date IS NULL",
        session["user_id"])
    notes_owed = rows[0]["n"]

    return render_template("index.html", comps=comps, today=today.isoformat(),
                           weeks=crunch_weeks(db, session["user_id"]), notes_owed=notes_owed)



# /week (GET): this shows everything that is due in the next 7 days (1 week) across all of the different comps
@app.route("/week")
@login_required
def week():
    """Show the unfinished deadlines for this week."""

    today = date.today() # gets today's date
    week_end = today + timedelta(days=6)  #this adds 6 days to today, so covers the entire week
    deadlines = db.execute(
        "SELECT id, title, due_date FROM requirements "
        "WHERE comp_id IN (SELECT id FROM comps WHERE user_id = ?) " # nested quiery to find requirements with comp_ids in that list
        # leaves user_id with a question mark so its "malleable" to what the specific case
        "AND kind = 'deadline' AND is_done = 0 AND due_date >= ? AND due_date <= ? "
        "ORDER BY due_date", # This is to put the soonest deadline first, which makes sense for a deadline page
        session["user_id"], today.isoformat(), week_end.isoformat()
    )

    # This is all the unfinished deadlines who already have a due date that has passed (before today)
    overdue = db.execute(
        "SELECT id, title, due_date FROM requirements "
        "WHERE comp_id IN (SELECT id FROM comps WHERE user_id =?) "
        "AND kind = 'deadline' AND is_done = 0 AND due_date < ? "
        "ORDER BY due_date",
        session["user_id"], today.isoformat()
    )
    # Now, week.html has to be filled with the deadlines for this week (inspo from Finance pset)
    return render_template("week.html", deadlines=deadlines, overdue=overdue)


# this runs and codes for a "Mark Done" button on the This Week's Deadlines page
# It reads which deadline was clicked, checks to ensure it belongs to the user that's logged-in
# Then, it goes to the database and marks it done, then sends user back to /week
# Inspo is "Mark sent" button on Notes Owed and Finance Pset
@app.route("/week/done", methods=["POST"]) # This ensures that it only runs when a form sends something here
@login_required
def week_done():
    """Marks the deadline clicked as finished."""

    request_id = request.form.get("id")

    db.execute(
        "UPDATE requirements SET is_done = 1 "
        "WHERE id = ? AND kind = 'deadline' AND comp_id IN (SELECT id FROM comps WHERE user_id = ?)",
        request_id, session["user_id"]
    )
    # This sets the deadline to done, only if it is also in my comps

    # Need to show a message so they know if it worked or not
    flash("Marked done.", "success")
    return redirect("/week")

# Now, we are adding /calendar.ics (GET): downloads all of the unfinished deadlines as a calendar file, which is an (.ics)
# this is something that Apple/Google calendar can import, which is just plain text in a set format that works for calendars
@app.route("/calendar.ics")
@login_required
def calendar_file():
    """Downloads all of the unfinished deadline that the user has as a calendar file for real-world efficiency"""

    # This is the exact same nested query structure that was used in week() altered to have all of the unfinished deadlines
    unfinished_deadlines = db.execute(
            "SELECT id, title, due_date FROM requirements "
            "WHERE comp_id IN (SELECT id FROM comps WHERE user_id =?) "
            "AND kind = 'deadline' AND is_done = 0 "
            "ORDER BY due_date",
            session["user_id"]
        )
    # All of the previous logic was from my nested query in week(), but the .ics calendar format and all of the following is using the help of AI
    # All of the following work is an AI-assisted draft that was reviewed, expanded, and slightly modified, as we were not taught this in the scope of the class
    stamp = date.today().strftime("%Y%m%d") # this presents today as a YYYYMMDD format that calendars use
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Compass//EN"] # this is a file header that was syntax I needed Claude for

    for each_deadline in unfinished_deadlines:
        title = each_deadline["title"].replace(",", "\\,").replace(";", "\\;")
        lines += ["BEGIN:VEVENT",
                  f"UID:compass-{each_deadline['id']}@compass",
                  f"DTSTAMP:{stamp}T000000Z",
                  f"DTSTART;VALUE=DATE:{each_deadline['due_date'].replace('-', '')}",
                  f"SUMMARY:{title}",
                  "END:VEVENT"]
    lines.append("END:VCALENDAR")
    # The above part is from Claude

    # This glues all the lines from above into one big string
    # .ics files use \r\n after each one
    final_text = ""
    for each_line in lines:
        final_text += each_line + "\r\n"
    # The above logic was mine, but the below is still my logic using Claude's syntax
    headers = {"Content-Type": "text/calendar", "Content-Disposition": "attachment; filename=compass-deadlines.ics"}

    return final_text, 200, headers
# This returns body then status code, which we learned in the Finance pset with apology()
# The new part which was the headers was inspired by Claude to make it download as an ics file

# ---------- Comps ----------

# /comp/new (GET, POST): GET shows a blank comp form. POST saves the comp and shows its page.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/comp/new", methods=["GET", "POST"])
@login_required
def comp_new():
    """Add a comp.

    Inputs: form fields name, club, start_date and end_date.
    Returns: comp_form.html, or a redirect to the new comp.
    """
    if request.method == "GET":
        form = {"name": "", "club": "", "start_date": date.today().isoformat(), "end_date": ""}
        return render_template("comp_form.html", comp=form, action="/comp/new", heading="Add comp")

    form = read_comp_form()
    error = check_comp_form(form)
    if error is not None:
        flash(error, "danger")
        return render_template("comp_form.html", comp=form, action="/comp/new", heading="Add comp")

    # Add the comp to this user's account. isoformat() always gives YYYY-MM-DD,
    # even if someone typed 2026-1-5, so dates still sort correctly as text.
    comp_id = db.execute(
        "INSERT INTO comps (user_id, name, club, start_date, end_date) VALUES (?, ?, ?, ?, ?)",
        session["user_id"], clean_text(form["name"], 80), clean_text(form["club"], 80),
        validate_date(form["start_date"]).isoformat(), validate_date(form["end_date"]).isoformat())

    flash("Comp added. Now add its requirements.", "success")
    return redirect("/comp?id=" + str(comp_id))


# /comp?id=N (GET): shows one comp with its progress, requirements and linked chats.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/comp")
@login_required
def comp_view():
    """Show one comp.

    Inputs: id in the URL.
    Returns: comp.html, or a 404 apology.
    """
    comp = get_comp(parse_id(request.args.get("id")))
    if comp is None:
        return apology("Not found", 404)
    add_status(comp)

    # Read this comp's requirements. "count" sorts before "deadline", so counts come first.
    requirements = db.execute(
        "SELECT * FROM requirements WHERE comp_id = ? ORDER BY kind, due_date, id", comp["id"])

    # Read this user's chats that are linked to this comp's requirements, newest first
    linked_chats = db.execute(
        "SELECT chats.*, requirements.title AS requirement_title "
        "FROM chats JOIN requirements ON chats.requirement_id = requirements.id "
        "WHERE requirements.comp_id = ? AND chats.user_id = ? "
        "ORDER BY chats.chat_date DESC, chats.id DESC", comp["id"], session["user_id"])

    return render_template("comp.html", comp=comp, requirements=requirements,
                           chats=linked_chats, today=date.today().isoformat())


# /comp/edit (GET, POST): GET ?id=N shows the form filled in. POST saves the changes
# and shows the comp.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/comp/edit", methods=["GET", "POST"])
@login_required
def comp_edit():
    """Edit a comp's name, club and dates.

    Inputs: id in the URL (GET), or form fields id, name, club, start_date and end_date (POST).
    Returns: comp_form.html, a redirect to the comp, or a 404 apology.
    """
    if request.method == "GET":
        comp = get_comp(parse_id(request.args.get("id")))
        if comp is None:
            return apology("Not found", 404)
        return render_template("comp_form.html", comp=comp, action="/comp/edit", heading="Edit comp")

    # Check who owns the comp before looking at the other fields
    comp = get_comp(parse_id(request.form.get("id")))
    if comp is None:
        return apology("Not found", 404)

    form = read_comp_form()
    error = check_comp_form(form)
    if error is None:
        start = validate_date(form["start_date"]).isoformat()
        end = validate_date(form["end_date"]).isoformat()

        # Count this comp's deadlines that would fall outside the new dates
        rows = db.execute(
            "SELECT COUNT(*) AS n FROM requirements "
            "WHERE comp_id = ? AND kind = 'deadline' AND (due_date < ? OR due_date > ?)",
            comp["id"], start, end)
        if rows[0]["n"] > 0:
            error = "Move or delete deadlines outside the new dates first."

    if error is not None:
        flash(error, "danger")
        return render_template("comp_form.html", comp=form, action="/comp/edit", heading="Edit comp")

    # Save the changes. user_id = ? checks the owner again.
    db.execute(
        "UPDATE comps SET name = ?, club = ?, start_date = ?, end_date = ? "
        "WHERE id = ? AND user_id = ?",
        clean_text(form["name"], 80), clean_text(form["club"], 80), start, end,
        comp["id"], session["user_id"])

    flash("Comp saved.", "success")
    return redirect("/comp?id=" + str(comp["id"]))


# /comp/delete (POST): deletes a comp and its requirements, keeps its chats,
# and shows the dashboard.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/comp/delete", methods=["POST"])
@login_required
def comp_delete():
    """Delete a comp.

    Inputs: form field id.
    Returns: a redirect to /, or an apology (404 or 500).
    """
    comp = get_comp(parse_id(request.form.get("id")))
    if comp is None:
        return apology("Not found", 404)

    # A SQLite transaction groups these changes: BEGIN starts it, COMMIT saves it,
    # and ROLLBACK cancels it.
    # https://www.sqlite.org/lang_transaction.html
    # The same BEGIN/COMMIT/ROLLBACK pattern is used for other multi-step writes below.
    # The transaction makes all three steps happen, or none of them.
    # Rows that point to other rows must be unlinked or deleted first.
    db.execute("BEGIN TRANSACTION")
    try:
        # Unlink this comp's chats, so the chats themselves are kept
        db.execute(
            "UPDATE chats SET requirement_id = NULL WHERE user_id = ? AND requirement_id IN "
            "(SELECT id FROM requirements WHERE comp_id = ?)", session["user_id"], comp["id"])
        # Delete the comp's requirements
        db.execute("DELETE FROM requirements WHERE comp_id = ?", comp["id"])
        # Delete the comp. user_id = ? checks the owner again.
        db.execute("DELETE FROM comps WHERE id = ? AND user_id = ?", comp["id"], session["user_id"])
        # Save all three changes
        db.execute("COMMIT")
    except Exception:
        # Something failed, so undo every change since BEGIN TRANSACTION
        db.execute("ROLLBACK")
        return apology("Could not delete", 500)

    flash("Comp deleted. Its chats were kept.", "success")
    return redirect("/")


# ---------- Requirements ----------

# /requirement/add (POST): adds a requirement and shows its comp, with a red message
# if a field is not valid.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/requirement/add", methods=["POST"])
@login_required
def requirement_add():
    """Add a requirement to a comp.

    Inputs: form fields comp_id, title, kind, and target_count or due_date.
    Returns: a redirect to the comp, or a 404 apology.
    """
    comp = get_comp(parse_id(request.form.get("comp_id")))
    if comp is None:
        return apology("Not found", 404)
    comp_url = "/comp?id=" + str(comp["id"])

    title = clean_text(request.form.get("title"), 100)
    if title is None:
        flash("Title must be 1 to 100 characters.", "danger")
        return redirect(comp_url)

    kind = request.form.get("kind")
    if kind not in ["count", "deadline"]:
        flash("Choose count or deadline.", "danger")
        return redirect(comp_url)

    # Only one of these applies to each kind. The other one stays None (NULL in SQL).
    target_count = None
    due_date = None

    if kind == "count":
        target_count = parse_positive_int(request.form.get("target_count"), 100)
        if target_count is None:
            flash("Target must be a whole number from 1 to 100.", "danger")
            return redirect(comp_url)
    else:
        due = validate_date(request.form.get("due_date"))
        if due is None:
            flash("Enter a valid due date.", "danger")
            return redirect(comp_url)
        # YYYY-MM-DD text compares in date order, so < and > work here
        due_date = due.isoformat()
        if due_date < comp["start_date"] or due_date > comp["end_date"]:
            flash("Due date must be within the comp's dates.", "danger")
            return redirect(comp_url)

    # Add the requirement. done_count and is_done start at 0 by default.
    db.execute(
        "INSERT INTO requirements (comp_id, title, kind, target_count, due_date) "
        "VALUES (?, ?, ?, ?, ?)", comp["id"], title, kind, target_count, due_date)

    flash("Requirement added.", "success")
    return redirect(comp_url)


# /requirement/delete (POST): deletes a requirement, keeps its chats, and shows its comp.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/requirement/delete", methods=["POST"])
@login_required
def requirement_delete():
    """Delete a requirement.

    Inputs: form field id.
    Returns: a redirect to the comp, or an apology (404 or 500).
    """
    req_id = parse_id(request.form.get("id"))

    # Ownership check: find the requirement only if its comp belongs to this user
    rows = db.execute(
        "SELECT requirements.* FROM requirements JOIN comps ON requirements.comp_id = comps.id "
        "WHERE requirements.id = ? AND comps.user_id = ?", req_id, session["user_id"])
    if len(rows) != 1:
        return apology("Not found", 404)

    # The transaction makes both steps happen, or neither
    db.execute("BEGIN TRANSACTION")
    try:
        # Unlink this requirement's chats, so the chats themselves are kept
        db.execute("UPDATE chats SET requirement_id = NULL WHERE requirement_id = ? AND user_id = ?",
                   req_id, session["user_id"])
        # Delete the requirement, which we already know this user owns
        db.execute("DELETE FROM requirements WHERE id = ?", req_id)
        # Save both changes
        db.execute("COMMIT")
    except Exception:
        # Something failed, so undo every change since BEGIN TRANSACTION
        db.execute("ROLLBACK")
        return apology("Could not delete", 500)

    flash("Requirement deleted. Its chats were kept.", "success")
    return redirect("/comp?id=" + str(rows[0]["comp_id"]))


# /progress (POST): scripts.js calls this with fetch. It sends back JSON, not a page,
# and scripts.js uses that to update the page without a reload.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/progress", methods=["POST"])
def progress():
    """Change one requirement's progress.

    Inputs: form fields id and action ("increment", "decrement" or "toggle").
    Returns: JSON with the new values, or JSON with an error and a 400, 401 or 404 code.
    """
    # We don't use @login_required here, because fetch needs JSON, not a login page
    if session.get("user_id") is None:
        return jsonify(ok=False, error="Please log in again."), 401

    req_id = parse_id(request.form.get("id"))
    action = request.form.get("action")
    if req_id is None or action not in ["increment", "decrement", "toggle"]:
        return jsonify(ok=False, error="Invalid request."), 400

    # apply_progress also checks that this user owns the requirement
    result = apply_progress(db, req_id, session["user_id"], action)
    if result is None:
        return jsonify(ok=False, error="Requirement not found."), 404
    if result == "wrong kind":
        return jsonify(ok=False, error="That action does not apply to this requirement."), 400
    return jsonify(result)


# ---------- Coffee chats ----------

# /chats (GET): shows all of the user's chats, newest first.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/chats")
@login_required
def chats():
    """Show the coffee-chat log.

    Inputs: none (uses the logged-in user).
    Returns: chats.html.
    """
    # Read only this user's chats, newest first
    rows = db.execute(
        "SELECT * FROM chats WHERE user_id = ? ORDER BY chat_date DESC, id DESC",
        session["user_id"])

    for chat in rows:
        # A plain JOIN would leave out chats that aren't linked, so look up each link separately
        chat["linked_to"] = None
        if chat["requirement_id"] is not None:
            # Find the linked requirement's title and its comp's name, if this user owns them
            links = db.execute(
                "SELECT requirements.title, comps.name AS comp_name "
                "FROM requirements JOIN comps ON requirements.comp_id = comps.id "
                "WHERE requirements.id = ? AND comps.user_id = ?",
                chat["requirement_id"], session["user_id"])
            if len(links) == 1:
                chat["linked_to"] = links[0]["comp_name"] + ": " + links[0]["title"]

    return render_template("chats.html", chats=rows)


# /chat/new (GET, POST): GET shows a blank chat form. POST saves the chat, adds 1 to
# the linked requirement, and shows the chat log.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/chat/new", methods=["GET", "POST"])
@login_required
def chat_new():
    """Log a coffee chat.

    Inputs: form fields person_name, person_role, chat_date, notes, follow_ups, requirement_id.
    Returns: chat_form.html, a redirect to /chats, or a 500 apology.
    """
    if request.method == "GET":
        form = {"person_name": "", "person_role": "", "chat_date": date.today().isoformat(),
                "notes": "", "follow_ups": "", "requirement_id": None}
        return render_template("chat_form.html", chat=form, requirements=get_count_requirements(),
                               action="/chat/new", heading="Log chat", today=date.today().isoformat())

    form = read_chat_form()
    error = check_chat_form(form)
    if error is not None:
        flash(error, "danger")
        return render_template("chat_form.html", chat=form, requirements=get_count_requirements(),
                               action="/chat/new", heading="Log chat", today=date.today().isoformat())

    person_name = clean_text(form["person_name"], 80)
    person_role = clean_text(form["person_role"], 80, required=False)
    chat_date = validate_date(form["chat_date"])
    notes = clean_text(form["notes"], 2000, required=False)
    follow_ups = clean_text(form["follow_ups"], 1000, required=False)
    req_id = form["requirement_id"]

    # Every chat owes a thank-you note, due 2 days later
    note_due_date = (chat_date + timedelta(days=2)).isoformat()
    note_draft = draft_thank_you(person_name, notes)

    # The transaction saves the chat and its +1 together, or neither
    db.execute("BEGIN TRANSACTION")
    try:
        # Add the chat and its thank-you note to this user's account
        db.execute(
            "INSERT INTO chats (user_id, requirement_id, person_name, person_role, chat_date, "
            "notes, follow_ups, note_draft, note_due_date) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            session["user_id"], req_id, person_name, person_role, chat_date.isoformat(),
            notes, follow_ups, note_draft, note_due_date)
        if req_id is not None:
            # Add 1 inside SQL, so two requests at once cannot lose an update.
            # check_chat_form already checked that this user owns the requirement.
            db.execute("UPDATE requirements SET done_count = done_count + 1 WHERE id = ?", req_id)
        # Save both changes
        db.execute("COMMIT")
    except Exception:
        # Something failed, so undo every change since BEGIN TRANSACTION
        db.execute("ROLLBACK")
        return apology("Could not save chat", 500)

    flash("Chat logged.", "success")
    return redirect("/chats")


# /chat/edit (GET, POST): GET ?id=N shows the form filled in. POST saves the changes,
# moves the +1 if the linked requirement changed, and shows the chat log.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/chat/edit", methods=["GET", "POST"])
@login_required
def chat_edit():
    """Edit a coffee chat.

    Inputs: id in the URL (GET), or form fields id, note_draft and the same fields as
            chat_new (POST).
    Returns: chat_form.html, a redirect to /chats, or an apology (404 or 500).
    """
    if request.method == "GET":
        chat = get_chat(parse_id(request.args.get("id")))
        if chat is None:
            return apology("Not found", 404)
        return render_template("chat_form.html", chat=chat, requirements=get_count_requirements(),
                               action="/chat/edit", heading="Edit chat", today=date.today().isoformat())

    # Check who owns the chat before looking at the other fields
    chat = get_chat(parse_id(request.form.get("id")))
    if chat is None:
        return apology("Not found", 404)

    form = read_chat_form()
    error = check_chat_form(form)
    if error is None and clean_text(form["note_draft"], 3000) is None:
        error = "Thank-you draft must be 1 to 3000 characters."
    if error is not None:
        flash(error, "danger")
        return render_template("chat_form.html", chat=form, requirements=get_count_requirements(),
                               action="/chat/edit", heading="Edit chat", today=date.today().isoformat())

    old_req_id = chat["requirement_id"]
    new_req_id = form["requirement_id"]

    # If the date changed and the note isn't sent, move its due date too.
    # Never rewrite the draft itself, because the user may have edited it.
    chat_date = validate_date(form["chat_date"])
    note_due_date = chat["note_due_date"]
    if chat_date.isoformat() != chat["chat_date"] and chat["note_sent_date"] is None:
        note_due_date = (chat_date + timedelta(days=2)).isoformat()

    # The transaction saves the chat and both counts together, or none of them
    db.execute("BEGIN TRANSACTION")
    try:
        if old_req_id != new_req_id:
            if old_req_id is not None:
                # Take 1 away from the old requirement, but never go below 0
                db.execute("UPDATE requirements SET done_count = done_count - 1 "
                           "WHERE id = ? AND done_count > 0", old_req_id)
            if new_req_id is not None:
                # Add 1 to the new requirement, which check_chat_form already checked
                db.execute("UPDATE requirements SET done_count = done_count + 1 WHERE id = ?",
                           new_req_id)
        # Save the chat's new values. user_id = ? checks the owner again.
        db.execute(
            "UPDATE chats SET requirement_id = ?, person_name = ?, person_role = ?, "
            "chat_date = ?, notes = ?, follow_ups = ?, note_draft = ?, note_due_date = ? "
            "WHERE id = ? AND user_id = ?",
            new_req_id, clean_text(form["person_name"], 80),
            clean_text(form["person_role"], 80, required=False),
            chat_date.isoformat(),
            clean_text(form["notes"], 2000, required=False),
            clean_text(form["follow_ups"], 1000, required=False),
            clean_text(form["note_draft"], 3000), note_due_date,
            chat["id"], session["user_id"])
        # Save every change
        db.execute("COMMIT")
    except Exception:
        # Something failed, so undo every change since BEGIN TRANSACTION
        db.execute("ROLLBACK")
        return apology("Could not save chat", 500)

    flash("Chat saved.", "success")
    return redirect("/chats")


# /chat/delete (POST): deletes a chat, takes 1 away from its linked requirement,
# and shows the chat log.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/chat/delete", methods=["POST"])
@login_required
def chat_delete():
    """Delete a coffee chat.

    Inputs: form field id.
    Returns: a redirect to /chats, or an apology (404 or 500).
    """
    chat = get_chat(parse_id(request.form.get("id")))
    if chat is None:
        return apology("Not found", 404)

    # The transaction makes both steps happen, or neither
    db.execute("BEGIN TRANSACTION")
    try:
        if chat["requirement_id"] is not None:
            # Undo the +1 this chat added, but never go below 0
            db.execute("UPDATE requirements SET done_count = done_count - 1 "
                       "WHERE id = ? AND done_count > 0", chat["requirement_id"])
        # Delete the chat. user_id = ? checks the owner again.
        db.execute("DELETE FROM chats WHERE id = ? AND user_id = ?", chat["id"], session["user_id"])
        # Save both changes
        db.execute("COMMIT")
    except Exception:
        # Something failed, so undo every change since BEGIN TRANSACTION
        db.execute("ROLLBACK")
        return apology("Could not delete", 500)

    flash("Chat deleted.", "success")
    return redirect("/chats")


# ---------- Notes Owed ----------

# /notes (GET): shows the thank-you notes the user still owes, with the earliest due first.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/notes")
@login_required
def notes():
    """Show the Notes Owed list.

    Inputs: none (uses the logged-in user).
    Returns: notes.html.
    """
    # Read this user's unsent notes. overdue is 1 if the due date is before today, or 0 if not.
    rows = db.execute(
        "SELECT id, person_name, person_role, chat_date, note_draft, note_due_date, "
        "note_due_date < ? AS overdue FROM chats "
        "WHERE user_id = ? AND note_sent_date IS NULL ORDER BY note_due_date",
        date.today().isoformat(), session["user_id"])
    return render_template("notes.html", notes=rows)


# /note/sent (POST): marks a thank-you note as sent and shows the Notes Owed list.
# Compass doesn't send the note. The user does that.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/note/sent", methods=["POST"])
@login_required
def note_sent():
    """Mark a thank-you note as sent.

    Inputs: form field id (the chat's id).
    Returns: a redirect to /notes, or a 404 apology.
    """
    chat_id = parse_id(request.form.get("id"))

    # Save today's date, but only if this user owns the chat and its note is still unsent.
    # After an UPDATE, db.execute returns how many rows changed.
    changed = db.execute(
        "UPDATE chats SET note_sent_date = ? WHERE id = ? AND user_id = ? "
        "AND note_sent_date IS NULL", date.today().isoformat(), chat_id, session["user_id"])

    if changed == 0:
        # Either this user has no such chat, or its note was already sent
        if get_chat(chat_id) is None:
            return apology("Not found", 404)
        flash("Already marked sent.", "warning")
        return redirect("/notes")

    flash("Marked sent.", "success")
    return redirect("/notes")


# ---------- Templates ----------

# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
def get_template(template_id):
    """Find one template. There is no owner check, because anyone logged in can view templates.

    Inputs: template_id (int, or None if the id was not valid).
    Returns: the template (dict), or None.
    """
    # Read one template by its id
    rows = db.execute("SELECT * FROM templates WHERE id = ?", template_id)
    if len(rows) != 1:
        return None
    return rows[0]


# /templates (GET): shows every public template, with the most copied first.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/templates")
@login_required
def templates_browse():
    """Show all templates.

    Inputs: none.
    Returns: templates.html.
    """
    # Read every template. JOIN gives one row per requirement, and GROUP BY turns those
    # back into one row per template, so COUNT(*) is its number of requirements.
    rows = db.execute(
        "SELECT templates.id, templates.name, templates.club, templates.description, "
        "templates.duration_days, templates.copy_count, COUNT(*) AS requirement_count "
        "FROM templates JOIN template_requirements "
        "ON templates.id = template_requirements.template_id "
        "GROUP BY templates.id ORDER BY templates.copy_count DESC, templates.id DESC")
    return render_template("templates.html", templates=rows)


# /template?id=N (GET): shows one template, its requirements and the copy form.
# Only its author sees the Delete button.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/template")
@login_required
def template_view():
    """Show one template.

    Inputs: id in the URL.
    Returns: template.html, or a 404 apology.
    """
    template = get_template(parse_id(request.args.get("id")))
    if template is None:
        return apology("Not found", 404)

    # Read the template's requirements in the order they were published
    requirements = db.execute(
        "SELECT * FROM template_requirements WHERE template_id = ? ORDER BY id", template["id"])

    # This only decides whether to show the button. template_delete checks the owner itself.
    is_author = template["user_id"] == session["user_id"]
    return render_template("template.html", template=template, requirements=requirements,
                           is_author=is_author, today=date.today().isoformat())


# /comp/publish (GET, POST): GET ?id=N shows the form filled in with the comp's name and club.
# POST saves a public template and shows it.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/comp/publish", methods=["GET", "POST"])
@login_required
def comp_publish():
    """Publish a comp's requirements as a public template.

    Inputs: id in the URL (GET), or form fields id, name, club and description (POST).
    Returns: publish.html, a redirect, or an apology (404 or 500).
    """
    if request.method == "GET":
        comp = get_comp(parse_id(request.args.get("id")))
        if comp is None:
            return apology("Not found", 404)
        form = {"id": comp["id"], "name": comp["name"], "club": comp["club"], "description": ""}
        return render_template("publish.html", form=form)

    # Check who owns the comp before looking at the other fields
    comp = get_comp(parse_id(request.form.get("id")))
    if comp is None:
        return apology("Not found", 404)

    # Keep exactly what was typed, so we can show it again after a mistake
    form = {"id": comp["id"], "name": request.form.get("name", ""),
            "club": request.form.get("club", ""),
            "description": request.form.get("description", "")}

    name = clean_text(form["name"], 80)
    club = clean_text(form["club"], 80)
    description = clean_text(form["description"], 500, required=False)
    if name is None or club is None:
        flash("Name and club must be 1 to 80 characters.", "danger")
        return render_template("publish.html", form=form)
    if description is None:
        flash("Description must be at most 500 characters.", "danger")
        return render_template("publish.html", form=form)

    # Read the comp's requirements, with counts first and then deadlines by date
    rows = db.execute(
        "SELECT * FROM requirements WHERE comp_id = ? ORDER BY kind, due_date, id", comp["id"])
    if len(rows) == 0:
        flash("Add at least one requirement before publishing.", "warning")
        return redirect("/comp?id=" + str(comp["id"]))

    start = validate_date(comp["start_date"])
    duration_days = (validate_date(comp["end_date"]) - start).days

    # The transaction saves the template and all its requirements, or nothing
    db.execute("BEGIN TRANSACTION")
    try:
        # Add the template, with this user as its author
        template_id = db.execute(
            "INSERT INTO templates (user_id, name, club, description, duration_days) "
            "VALUES (?, ?, ?, ?, ?)", session["user_id"], name, club, description, duration_days)
        for row in rows:
            # Store how many days after the start a deadline is, not its date,
            # so it still works for a comp that starts on another day
            day_offset = None
            if row["kind"] == "deadline":
                day_offset = (validate_date(row["due_date"]) - start).days
            # Add one requirement. Leave out done_count and is_done, so progress stays private.
            db.execute(
                "INSERT INTO template_requirements "
                "(template_id, title, kind, target_count, day_offset) VALUES (?, ?, ?, ?, ?)",
                template_id, row["title"], row["kind"], row["target_count"], day_offset)
        # Save everything
        db.execute("COMMIT")
    except Exception:
        # Something failed, so undo every change since BEGIN TRANSACTION
        db.execute("ROLLBACK")
        return apology("Could not publish template", 500)

    flash("Template published.", "success")
    return redirect("/template?id=" + str(template_id))


# /template/copy (POST): makes the user a new comp from a template and shows that comp.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/template/copy", methods=["POST"])
@login_required
def template_copy():
    """Copy a template into a new comp, with dates based on the chosen start date.

    Inputs: form fields id and start_date.
    Returns: a redirect to the new comp (or to the template if the date is not valid),
             or an apology (404 or 500).
    """
    template = get_template(parse_id(request.form.get("id")))
    if template is None:
        return apology("Not found", 404)

    # Python's last date is in the year 9999, and adding days past it would cause an error.
    # 2100 is far later than any real comp.
    start = validate_date(request.form.get("start_date"))
    if start is None or start.year > 2100:
        flash("Enter a valid start date.", "danger")
        return redirect("/template?id=" + str(template["id"]))
    end = start + timedelta(days=template["duration_days"])

    # Read the template's requirements in the order they were published
    rows = db.execute(
        "SELECT * FROM template_requirements WHERE template_id = ? ORDER BY id", template["id"])

    # The transaction prevents a half-copied comp if something fails partway
    db.execute("BEGIN TRANSACTION")
    try:
        # Add the new comp to this user's account
        comp_id = db.execute(
            "INSERT INTO comps (user_id, name, club, start_date, end_date) VALUES (?, ?, ?, ?, ?)",
            session["user_id"], template["name"], template["club"],
            start.isoformat(), end.isoformat())
        for row in rows:
            # Turn each deadline's offset back into a date
            due_date = None
            if row["kind"] == "deadline":
                due_date = (start + timedelta(days=row["day_offset"])).isoformat()
            # Add one requirement. done_count and is_done start at 0 by default.
            db.execute(
                "INSERT INTO requirements (comp_id, title, kind, target_count, due_date) "
                "VALUES (?, ?, ?, ?, ?)",
                comp_id, row["title"], row["kind"], row["target_count"], due_date)
        # Add 1 inside SQL, so two copies at the same time are both counted
        db.execute("UPDATE templates SET copy_count = copy_count + 1 WHERE id = ?", template["id"])
        # Save everything
        db.execute("COMMIT")
    except Exception:
        # Something failed, so undo every change since BEGIN TRANSACTION
        db.execute("ROLLBACK")
        return apology("Could not copy template", 500)

    flash(f'Copied "{template["name"]}" into your dashboard.', "success")
    return redirect("/comp?id=" + str(comp_id))


# /template/delete (POST): lets the author delete a template, then shows all templates.
# Comps already copied from it don't change.
# AI-assisted first draft (Claude Code), reviewed and adapted by the project team.
@app.route("/template/delete", methods=["POST"])
@login_required
def template_delete():
    """Delete a template.

    Inputs: form field id.
    Returns: a redirect to /templates, or an apology (404 or 500).
    """
    template_id = parse_id(request.form.get("id"))

    # Ownership check: anyone can view a template, but only its author can delete it
    rows = db.execute(
        "SELECT id FROM templates WHERE id = ? AND user_id = ?", template_id, session["user_id"])
    if len(rows) != 1:
        return apology("Not found", 404)

    # The transaction makes both steps happen, or neither.
    # The requirements point to the template, so they must be deleted first.
    db.execute("BEGIN TRANSACTION")
    try:
        # Delete the template's requirements
        db.execute("DELETE FROM template_requirements WHERE template_id = ?", template_id)
        # Delete the template. user_id = ? checks the author again.
        db.execute("DELETE FROM templates WHERE id = ? AND user_id = ?",
                   template_id, session["user_id"])
        # Save both changes
        db.execute("COMMIT")
    except Exception:
        # Something failed, so undo every change since BEGIN TRANSACTION
        db.execute("ROLLBACK")
        return apology("Could not delete", 500)

    flash("Template deleted. Comps copied from it were kept.", "success")
    return redirect("/templates")

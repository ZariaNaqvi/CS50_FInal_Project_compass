# Compass

By Zaria Naqvi and Shravya Reddivari (sreddivari@college.harvard.edu)

Compass is a web app for students managing several club application processes
("comps") at once. For each comp, students can track count-based goals and
deadlines, see progress against the time remaining, and get a warning when a
week has several unfinished deadlines.

Compass also keeps coffee-chat notes and thank-you notes owed in one place.
Students can publish a comp's requirements as a reusable template or copy a
public template and set their own start date. A published template shares only
its requirements, not the author's progress, coffee chats, or notes.

## Video

**Video URL:** _TODO: paste the unlisted project-video URL here before submission._

## Requirements

- Python 3.15.2 (the intended CS50 course environment).
- The exact Python package versions in `requirements.txt`:
  - `cs50==9.5.0`
  - `Flask==3.1.3`
  - `Flask-Session==0.8.0`
  - `Werkzeug==3.1.9`
- SQLite 3, available in the CS50 environment and used through `cs50.SQL`.
- A modern web browser with internet access. Bootstrap 5.3.8 is loaded from a
  CDN.

Compass runs in [cs50.dev](https://cs50.dev/). No separate database server,
API key, or external service is required.

## Setup

The commands below assume the CS50.dev terminal or a macOS/Linux shell. They
clone the project, create an isolated Python environment, install the pinned
packages, and create the demo database:

```bash
git clone https://github.com/ZariaNaqvi/CS50_FInal_Project_compass.git
cd CS50_FInal_Project_compass
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python seed.py
```

`python seed.py` recreates `compass.db` from `schema.sql` and adds the demo
accounts and sample data. **It deletes and replaces the current database each
time it runs.** Back up `compass.db` first if you need to keep data entered
through the app.

## Configuration

No API keys, environment variables, or user settings are needed. Compass uses
a local SQLite database named `compass.db` and filesystem-backed Flask
sessions. User passwords are stored as hashes.

## Running

From the project directory, with the virtual environment activated, run:

```bash
python -m flask --app app run
```

In cs50.dev, open the forwarded URL shown in the terminal or Ports tab. You
should see the Compass login page. In a local browser, the default address is
`http://127.0.0.1:5000/`.

The seeded demo accounts are:

| Username | Password | Purpose |
|---|---|---|
| `demo` | `compass50` | Sample dashboard, comps, chats, and notes |
| `mentor` | `compass50` | Author of the sample public templates |

Use **Register** to create another account.

## Using Compass

1. **Log in or register.** Start with `demo` / `compass50`, or create an
   account using a username and password.
2. **Review the dashboard.** Each comp card shows its completion percentage,
   status, dates, and next unfinished deadline. Status compares work completed
   with the fraction of the comp's time that has passed; a finished comp is
   marked complete.
3. **Add or edit a comp.** Choose **Add comp** to enter a name, club, start
   date, and end date. Open a comp and choose **Edit comp** to change those
   fields. A comp's dates cannot be shortened past one of its deadlines.
4. **Track requirements.** On a comp page, add a **Count** requirement, such
   as attending four events, or a **Deadline** requirement with a due date.
   Count goals have `+` and `-` controls; deadlines have a **Mark done**
   control. Progress changes update without reloading the page. Requirements
   cannot currently be edited; delete one and add it again instead.
5. **Watch for crunch weeks.** The dashboard warns about Monday-to-Sunday
   weeks with at least three unfinished deadlines across your comps. The demo
   data includes an example.
6. **Review this week's deadlines.** Open **This Week's Deadlines** to see
   overdue work and unfinished deadlines due within the next seven days. Use
   **Mark done** to finish a deadline, or download the unfinished deadlines
   as an iCalendar (`.ics`) file to import into a calendar app.
7. **Log a coffee chat.** In **Chats**, choose **Log chat**, enter the
   person's name, role, date, and notes, and optionally link the chat to one
   of your count requirements. A linked chat adds one to that count. You can
   edit or delete a chat later.
8. **Send thank-you notes.** **Notes Owed** lists unsent notes, due two days
   after each chat. Compass creates a fixed starter draft from the person's
   first name and the first sentence of your notes; it does not call an AI
   service or send the note. Edit or copy the draft yourself, send it outside
   Compass, then choose **Mark sent**.
9. **Copy a template.** In **Templates**, open a template, choose a start date,
   and select **Copy to my comps**. Its deadlines are shifted relative to your
   start date, and the copied comp begins with no progress.
10. **Publish a template.** Open one of your comps and select **Publish as
   template**. The template is public and includes the comp's requirements,
   but not its progress, chats, or notes. Only its author can delete it.
11. **Log out.** Use **Log out** in the navigation bar when finished.

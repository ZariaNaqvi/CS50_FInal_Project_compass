# Compass

By Zaria Naqvi and Shravya [last name] (sreddivari@college.harvard.edu)

Compass is a web app that helps Harvard students keep every club comp in one place. For each comp you add its requirements, such as "attend 4 events" or "case deliverable due Dec 1," and Compass shows a progress bar and tells you whether you are on track or behind based on how much work is done versus how much time is left. It logs your coffee chats, links each chat to the requirement it counts toward, and keeps a Notes Owed list so every chat gets a thank-you note within 2 days, with a starter draft filled in from your chat notes.

Compass is for first-years comping several clubs at once. Students who finish a comp can publish its requirements as a public template so others can copy it in one click, with due dates moved to their own start date. Compass also warns you about crunch weeks with 3 or more deadlines across all your comps.

## Video

[YOUTUBE URL]

## Requirements

- Runs in cs50.dev (CS50's Visual Studio Code for the web) with no extra installation beyond the Python packages below.
- Python 3.15.2
- Python packages, pinned to these versions in `requirements.txt` (`app.py` works around a bug in cs50 9.5.0, so use exactly these):
  - cs50 9.5.0
  - Flask 3.1.3
  - Flask-Session 0.8.0
  - Werkzeug 3.1.9
- SQLite 3 (built into cs50.dev)
- A web browser with internet access (Bootstrap 5.3.8 loads from a CDN)

## Setup

Unzip the project so that `app.py` is inside a folder named `compass`, then run:

```bash
cd compass
pip install -r requirements.txt
python seed.py
```

`python seed.py` creates `compass.db` from `schema.sql` and fills it with demo data. It is safe to run again; it resets the database each time, which also deletes any accounts you registered. If the app was open, log out and log in again afterwards. The ZIP already includes a seeded `compass.db`, but running `seed.py` makes the demo dates relative to today.

## Configuration

No API keys, environment variables or settings are needed.

## Running

```bash
flask run
```

In cs50.dev, open the forwarded URL that appears in the terminal (or the Ports tab). You should see the Compass login page.

Demo account: username `demo`, password `compass50`.
A second account, `mentor` (password `compass50`), exists only as the author of the three sample templates.

## Using

1. **Log in** as `demo` / `compass50`, or click Register to make your own account.
2. **Dashboard.** Each comp is a card with a progress bar and a badge: "on track" (green), "behind" (gold) or "complete" (crimson). Status compares the percent of work done with the percent of the comp's time that has passed. The demo has one comp on track and one behind.
3. **Add a comp.** On the dashboard, click "Add comp," enter its name, club, start date and end date, and click Save. To change it later, open the comp and click "Edit comp"; "Delete comp" removes it and its requirements (any chats linked to it are kept).
4. **Add requirements.** Open a comp. Under "New requirement," type a description, choose Count (and set a target, such as 4 events) or Deadline (and set a due date), then click "Add requirement." Each requirement has a Delete button. Requirements cannot be edited; delete one and add it again instead.
5. **Crunch warning.** At the top of the dashboard, a yellow alert lists any week (Monday to Sunday) with 3 or more unfinished deadlines across all comps. The demo data has one.
6. **Update a requirement.** Open a comp, then click "+" or "-" on a count requirement or "Mark done" on a deadline. The count, progress bar and badge update without reloading the page.
7. **Log a coffee chat.** Go to Chats, click "Log chat," enter who you met, the date and your notes, and choose the requirement it counts toward (for example "Writing Comp: Pitch story ideas"). Saving adds 1 to that requirement. Each chat in the list has Edit and Delete buttons.
8. **Notes Owed.** Go to Notes Owed. Each chat has a thank-you note due 2 days after the chat, with a starter draft using the person's first name and the first sentence of your notes. Select and copy the draft text, change it with "Edit draft" if you like, then click "Mark sent." Overdue notes have a crimson border.
9. **Copy a template.** Go to Templates, open one, pick a start date and click "Copy to my comps." Due dates are placed relative to that date, and the new comp starts at zero progress.
10. **Publish a comp.** Open one of your comps and click "Publish as template." Templates are public. Only requirements are shared, never your progress or chats.
11. **Delete a template.** Open a template you published; you will see "You published this" and a Delete button. Only the author can delete a template, and comps already copied from it are not affected.
12. **Log out** from the navbar.

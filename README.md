# ResolveIt

A small, standalone digital complaint management portal built with Django.
Citizens register, submit complaints in three steps, and follow each one on a
status tracker and history timeline. Staff manage complaints in Django Admin.

ResolveIt shares nothing with any other project: its own project
(`complaint_config`), app (`complaints`), SQLite database, secret key,
templates, static files, virtualenv and cookies (`resolveit_session`,
`resolveit_csrf`, no cookie domain). There is no email, SMS or AI integration.

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_complaints   # optional: fictional users and complaints
python manage.py runserver 127.0.0.1:8009
```

Open http://127.0.0.1:8009/

| Who | Username | Password | Where |
|---|---|---|---|
| Citizen (fictional) | `asha_k` or `ravi_m` | `resolveit-demo-1` | http://127.0.0.1:8009/login/ |
| Admin (fictional) | `resolveit_admin` | `resolveit-admin-1` | http://127.0.0.1:8009/admin/ |

These accounts exist only if you run `seed_complaints`; change the passwords
before using the project for anything real. To make your own admin instead:
`python manage.py createsuperuser`.

The first start creates `.secret_key` (unique to your machine, git-ignored).
The database is `db.sqlite3` next to `manage.py`.

## Using it

**Citizens:** register, choose *New complaint*, pick a category (Electricity, Water,
Cleanliness, Infrastructure, Other), describe the problem, review and submit.
You get a number like `RI-20261205-K7M2QX`. *My complaints* lists only your own;
opening someone else's number returns 404.

**Admin:** in Django Admin open *Complaints*. Change **Status** (Pending, In Progress,
Resolved) and/or type an official message in the empty row of **History and
responses**, then Save. Both appear on the citizen's timeline. Citizen-written
fields are read-only for staff, and complaints cannot be created from admin.
Staff accounts need the right model permissions (superusers have them all).

## Check and test

```bash
python manage.py check
python manage.py test
```

23 tests cover: cookie/session settings, unique complaint numbers, registration/login/logout,
submission and validation, the five categories, history entries, user-only visibility,
blocked admin access for ordinary and under-privileged staff, admin status updates and
responses, and the seed command.

## How it works

| Piece | File |
|---|---|
| `Complaint` (unique number, category, status) and `ComplaintUpdate` (history) | `complaints/models.py` |
| Citizen views (submit, list, detail) | `complaints/views.py` |
| Admin screen, status logging, responses | `complaints/admin.py` |
| Settings | `complaint_config/settings.py` |
| Templates | `templates/` |
| Styles and step-form script | `static/css/resolveit.css`, `static/js/resolveit.js` |

- **Complaint number:** `RI-<date>-<6 characters>`, drawn from letters and digits without look-alikes, checked for uniqueness.
- **History:** every complaint starts with a "Submitted" entry. Admin status changes and responses each add an entry, so nothing is overwritten.
- **Step form:** JavaScript shows one step at a time and validates each; without JavaScript all three steps appear on one page and the server still validates.

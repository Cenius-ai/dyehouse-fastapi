# Installing Dyehouse

This is the full step-by-step install. `README.md` is the short version.

## 1. Prerequisites

| Requirement | Notes |
| --- | --- |
| Python 3.10 or newer | 3.11 is what the project is developed and tested on. Check with `python3 -V`. |
| pip | Ships with Python. `python3 -m pip --version`. |
| POSIX shell | Any `sh` will run the two scripts. |

No database server, no Redis, no mail server, no image library and no cloud credentials are
needed at any point. SQLite and the local filesystem are the whole runtime.

## 2. Package manager

Dependencies are declared in `requirements.txt` at the project root and installed with **pip**
(no lockfile alternative, no other package manager involved):

```bash
python3 -m pip install -r requirements.txt
```

Pinned packages: `fastapi`, `uvicorn`, `starlette`, `jinja2`, `sqlalchemy`, `python-multipart`,
`itsdangerous`, `bcrypt`, `httpx`, `pytest`.

## 3. One-command install

```bash
sh install.sh
```

`install.sh` runs, in order:

1. `python3 -m pip install --upgrade pip setuptools wheel`
2. `python3 -m pip install -r requirements.txt`
3. copies `.env.example` to `.env` if you do not have one, and writes a freshly generated
   `SESSION_SECRET` into it
4. `python3 -m app.seed` — creates the SQLite schema and seeds the demo library
5. `python3 -c "import app.main"` — a cheap self-check that the dependencies are complete

It then **exits**. It never starts the server: the server is its own command (step 5).

The script installs nothing at system level, never calls `sudo`, and is safe to run repeatedly
(every step is a no-op the second time).

## 4. Seeding without the install script

```bash
python3 -m app.seed
```

Expected first-run output:

```
Seeded 2 users, 16 recipes, 12 swatches
```

Both demo accounts get their own copy of the same library (8 recipes, 6 swatches, 6 photos each).

Run it again and it prints:

```
Already seeded - nothing to do
```

Seeding is also idempotent on the normal boot path: `uvicorn` creates the schema and seeds the
demo library when the database has no users, so a fresh clone is populated even if you skip this
step. If a photo file is ever missing from `uploads/`, boot regenerates it.

## 5. Run in development

```bash
sh start.sh
```

which is exactly:

```bash
uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
```

Open <http://localhost:8000>: `/` is the public front page when you are signed out and the
dashboard when you are signed in. A self-hosted route index is at <http://localhost:8000/docs>
and the OpenAPI schema at <http://localhost:8000/openapi.json>.

## 6. Test

```bash
python3 -m pytest
```

Expected: `75 passed`. The suite uses its own temporary SQLite file and uploads directory, needs
no network, and finishes in well under a minute.

## 7. Sign in

| Email | Role | Password |
| --- | --- | --- |
| cenius@cenius.ai | admin — a seeded demo library | cenius |
| demo@dyehouse.test | admin — a seeded demo library | dyehouse123 |

Both credentials are printed on the sign-in card and there is a one-click demo sign-in button
(that button signs in as `demo@dyehouse.test`).
Demo accounts are for evaluation; delete the row (or the `app/db/dyehouse.db` file) before a
production deploy.

## 8. Where things are written

| Path | Written by | Notes |
| --- | --- | --- |
| `app/db/dyehouse.db` | first boot or `python3 -m app.seed` | SQLite; delete it to start over |
| `uploads/<uuid>.png` | swatch uploads and seeding | never mounted at a public URL |
| password hashes | sign-up and seeding | bcrypt (`$2b$`), never logged or rendered |
| `.env` | `install.sh` | holds the generated `SESSION_SECRET`; gitignored |

## 9. Troubleshooting

| Symptom | Fix |
| --- | --- |
| `ModuleNotFoundError: No module named 'jinja2'` (or sqlalchemy, multipart) | the dependency step did not finish: `python3 -m pip install -r requirements.txt` |
| `Address already in use` | something else holds `$PORT`; start with `PORT=8011 sh start.sh` |
| Pages render without styling | `/static` is not being served; check the server log for a static mount error |
| A photo shows a broken tile | the file was removed from `uploads/`; restart the app to regenerate seeded photos |
| Sign-in says the account is wrong after re-seeding | `app/db/dyehouse.db` holds an older account: delete the file and restart to reseed |
| Login works but the page bounces back to `/login` | your browser is dropping the session cookie; make sure you are not blocking cookies for the host |

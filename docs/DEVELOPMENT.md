# Developer guide

How to set up, run and work on **Rate My Classes**. For what the project is, see the [main README](../README.md).

## Tech stack

**Frontend**
- React 19 with JavaScript (JSX)
- Vite 8 as the dev server and build tool, which also proxies `/api` calls to the backend
- oxlint for linting

**Backend**
- Python 3.14, managed with [uv](https://docs.astral.sh/uv/) (installs Python and all packages from a lockfile)
- FastAPI for the REST API (auto-generated docs at `/docs`)
- SQLModel for database models and queries (built on SQLAlchemy and Pydantic)
- Uvicorn as the server
- python-dotenv to load the database connection from `.env`

**Database**
- PostgreSQL hosted on Neon (cloud), connected through psycopg2
- Each developer works on their own Neon branch, so testing and resets don't affect anyone else
- A GitHub Actions workflow creates a temporary Neon branch for each pull request and deletes it when the PR closes

## Prerequisites (install once)

| Tool | Get it |
|---|---|
| **uv** | macOS: `brew install uv` · Windows: `winget install astral-sh.uv` · [other options](https://docs.astral.sh/uv/getting-started/installation/) |
| Node.js 20.19+ or 22.13+ | [nodejs.org](https://nodejs.org) |
| Git | [git-scm.com](https://git-scm.com) |

You don't need to install Python yourself. uv downloads Python 3.14 automatically.

## First-time setup

```bash
git clone https://github.com/createdbyct/IT326_Segfault-Society_ClassProject.git
cd IT326_Segfault-Society_ClassProject
```

**macOS / Linux**
```bash
chmod +x rmc-start.sh
./rmc-start.sh setup
```

**Windows (PowerShell)**
```powershell
.\rmc-start.ps1 setup
```

`rmc-start` is the one script for everything. Run it with no command for a menu, which stays open until you choose `q` (Ctrl+C stops a running command, like the app, and returns to the menu; on Windows the app opens in its own window instead). You can also run a command directly, e.g. `./rmc-start.sh test`:

| Command | What it does |
|---|---|
| `setup` | First-time setup, or after pulling new changes. `setup --reset-db` re-enters the database link. |
| `dev` | Starts the backend (port 2626) and frontend (port 5173). |
| `test` | Runs the backend tests on a temporary database. `test review_ops` runs one file; `test review_ops -k like` picks tests by name. |
| `test-neon` | Runs the tests on your Neon test branch (`TEST_DATABASE_URL`; it asks for it the first time). The test branch is wiped. |
| `db-links` | Changes the main, pooled and test database connection strings in `backend/.env`. |
| `init-db` | Creates any missing tables. Nothing is deleted. |
| `reset-db` | Asks which database (main, test or both) and whether to reset (rebuild empty tables) or fully wipe (leave it empty), then asks you to confirm. Skip the questions with `--test`, `--both`, `--wipe`, `--yes`. |
| `seed-db` | Adds dummy data (3 universities, 10 professors, 6 accounts, 24 classes, 115 reviews, likes and favorites; some codes and names repeat at different universities) to main, test or both. Nothing is deleted, and running it again adds no duplicates. Sample accounts: `alex_r`, `bri_t`, `chris_k`, `dana_m`, `eli_s`, `fay_w`, password `Password1!`. Skip the questions with `--test`, `--both`, `--yes`. |

The scripts it runs live in `scripts/`.
If PowerShell blocks the script, run this once first:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### Database connection (required)

Setup asks you to paste your Neon `DATABASE_URL`. Get it from the Neon console: open the project, click **Connect**, and copy the connection string for your branch. Setup saves it to `backend/.env` and creates the tables. Press Enter to skip if you don't have it yet, and re-run setup later.

To change it later: `./rmc-start.sh db-links` (Windows: `.\rmc-start.ps1 db-links`).

Setup also creates a random `SECRET_KEY` in `backend/.env`, which signs the sign-in tokens. Nothing to type.

`.env` holds the database password. **Never commit it**; it's already in `.gitignore`.

## Running the app

| | macOS / Linux | Windows |
|---|---|---|
| Start backend + frontend | `./rmc-start.sh dev` | `.\rmc-start.ps1 dev` |

Then open:

- **App:** http://localhost:5173
- **API docs (try endpoints here):** http://127.0.0.1:2626/docs

Stop with **Ctrl+C**.

**Dummy data:** an empty database has nothing to look at. Run `./rmc-start.sh seed-db` (menu option 8) for 24 classes with reviews, likes and favorites, then sign in as `alex_r`, `bri_t`, `chris_k`, `dana_m`, `eli_s` or `fay_w` with the password `Password1!`.

## How the frontend talks to the backend

The frontend never calls `fetch` directly. Every backend route has one function in `frontend/src/api/index.js` (for example `classes.search()` or `reviews.like()`), which calls `frontend/src/api/client.js`. That sends the request to `/api/...`, adds the sign-in token, and Vite forwards it to the backend without the `/api`:

```js
// frontend: GET /classes?code=IT326 on the backend
import { classes } from '../api/index.js';
const results = await classes.search({ code: 'IT326' });
```

On the backend, every route in `backend/src/routes.py` calls exactly one method on the one shared `Controller`. The Controller calls the `Service` (which checks the input and the rules, like "only the author can edit a review"), and the Service calls the `Ops` classes in `backend/src/operations/`, which talk to the database. Routes never skip a layer:

```
routes.py  →  Controller  →  Service  →  AccountOps / CourseOps / ReviewOps / ...  →  database
```

Routes are written **without** `/api` (e.g. `@router.get("/classes")`). Signed-in routes need `Authorization: Bearer <token>`; the token comes from `POST /auth/signin`, and the Swagger page at `/docs` has an **Authorize** button for it.

## Project layout

```
backend/
  pyproject.toml    Python dependencies (edit with `uv add`, not by hand)
  uv.lock           exact package versions everyone installs (commit this)
  .python-version   Python version uv uses (3.14)
  run.py            starts the API (port 2626)
  init_db.py        creates database tables from the models
  reset_db.py       resets or wipes main and/or test (./rmc-start.sh reset-db)
  seed_db.py        adds dummy data (./rmc-start.sh seed-db)
  .env.example      template for backend/.env
  src/
    main.py         creates the app (CORS, health check) and adds the routes
    routes.py       the API routes; each calls one Controller method
    controller.py   the one shared Controller (also knows who's signed in)
    service.py      checks input and rules, then calls the Ops classes
    operations/     AccountOps, CourseOps, ReviewOps, ProfessorOps, UniversityOps (database work)
    models/         SQLModel tables: Account, Course, University, Professor, Review, ReviewDetails, link tables
    auth.py         creates and checks sign-in tokens (uses SECRET_KEY)
    database.py     database connection
    testing/        pytest tests: per Ops class, per use case, and API tests (test_api.py)
frontend/
  src/api/          the only code that calls the backend (index.js has one function per route)
  src/pages/        one file per page
  vite.config.js    dev server + /api proxy
docs/
  frontend_features_not_in_backend.txt   features from the first designs the backend doesn't have yet
```

## Backend commands

Run these from `backend/`. `uv run` uses the project's Python and packages automatically, with no venv to activate:

| Task | Command |
|---|---|
| Start the API only | `uv run python run.py` |
| Create missing tables | `uv run python init_db.py` |
| Drop + recreate all tables (deletes data on your branch) | `uv run python reset_db.py` |
| Add a package | `uv add <package>` |
| Remove a package | `uv remove <package>` |
| Install after pulling changes | `uv sync` |

`uv add` updates `pyproject.toml` and `uv.lock`. Commit both so everyone gets the same versions.

## Adding a new table

1. Create the model in `backend/src/models/` (copy a small one like `university.py` as a starting point).
2. Import it in `backend/init_db.py`, `backend/reset_db.py` and `seed()` in `backend/seed_db.py`.
3. Run `uv run python init_db.py` from `backend/`.

`init_db.py` only creates tables that don't exist yet. To change an existing table's columns, use `reset_db.py` on your own Neon branch (or add the column by hand in the Neon SQL editor to keep your data).

## Frontend packages

`cd frontend && npm install <package>` (updates `package.json` automatically). Commit `package.json` and `package-lock.json`.

## Troubleshooting

- **`uv: command not found`:** install uv (see Prerequisites), then open a new terminal.
- **`Missing DATABASE_URL`:** `backend/.env` is missing or empty. Run `./rmc-start.sh db-links`.
- **A teammate added a package:** run `uv sync` in `backend/` (or just `./rmc-start.sh dev`, since `uv run` syncs automatically). For frontend packages, run `npm install` in `frontend/`.
- **Something's broken after moving the folder:** delete `backend/.venv` and re-run setup.
- **Port already in use:** something from a previous run is still going. Close old terminals or restart.
- **`column ... does not exist` (500 errors):** the code added a column your Neon branch doesn't have yet. Run `./rmc-start.sh reset-db` and then `seed-db`, or add the column in the Neon SQL editor to keep your data.
- **Signed out after the backend restarts:** the backend keeps the list of signed-in users in memory, so a restart signs everyone out. Sign in again.
- **Nothing on the site:** your database is empty. Run `./rmc-start.sh seed-db` for dummy data.

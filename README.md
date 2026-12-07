<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg">
  <img src="docs/images/logo-light.svg" alt="Rate My Classes" width="420">
</picture>

### Measure twice. Enroll once.

**Rate My Classes** lets students score and review the *classes* they've taken (not the professors), so the next student can pick a semester that won't eat them alive.

An IT 326 class project by **Segfault Society**.

![React](https://img.shields.io/badge/React-19-14513b?logo=react&logoColor=ffd23f&labelColor=1f6b4f)
![Vite](https://img.shields.io/badge/Vite-8-14513b?logo=vite&logoColor=ffd23f&labelColor=1f6b4f)
![FastAPI](https://img.shields.io/badge/FastAPI-SQLModel-14513b?logo=fastapi&logoColor=ffd23f&labelColor=1f6b4f)
![Python](https://img.shields.io/badge/Python-3.14-14513b?logo=python&logoColor=ffd23f&labelColor=1f6b4f)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-14513b?logo=postgresql&logoColor=ffd23f&labelColor=1f6b4f)

[Quick start](#quick-start) · [Features](#features) · [Tech stack](#tech-stack) · [Team](#team) · [Developer guide](docs/DEVELOPMENT.md)

</div>

<br>

![Rate My Classes home page](docs/images/home.png)

## Why

Registration is a guess. Most rating sites score *professors*, but what you actually want to know is what the **class** is like: whether it's worth taking, how it's graded, whether you need the textbook or have to show up.

Rate My Classes measures each class like a ruler:

- **One score, 0–5.** Every class gets the average of its reviews, shown like `4.6 / 5.0`.
- **The details that matter.** Each review records the grade, semester and year, the professor, and whether the textbook and attendance were required, and you can filter by any of them.
- **Honest by design.** Reviews are anonymous, and the reviews other students find useful rise to the top with likes.

## Features

| | |
|---|---|
| 🔎 **Find a class** | Search by any part of the course code or class name (`IT326`, `calculus`), and narrow it to one university. |
| 📏 **Class pages** | The score ruler, the number of reviews, and reviews you can filter by semester, year, grade, rating, textbook, attendance and professor, or sort by most liked. |
| ✍️ **Rate a class** | Pick the professor (or add them), the semester, year and grade, whether the textbook and attendance were required, a score from 1 to 5 and a comment. Edit or delete your review any time. |
| 👍 **Like / dislike** | Like or dislike reviews, see the counts, and take your vote back by pressing it again. |
| 🏆 **Top 10 / Bottom 10** | The highest- and lowest-scored classes. |
| ⭐ **Favorites** | Save classes, sort them, and swap one for another. |
| ➕ **Add a class** | Add a missing class (code, name and university). It shows matching classes first, and can add a new university or professor if it isn't listed. Whoever adds a class can edit or delete it. |
| 👤 **Accounts** | Sign up with a username, email and password. Your account page lists your reviews and favorites; change your email or password, or delete the account. |

<table>
  <tr>
    <td width="50%"><img src="docs/images/class-page.png" alt="Class page"><br><sub><b>Class page:</b> score, reviews, likes and filters</sub></td>
    <td width="50%"><img src="docs/images/rate-a-class.png" alt="Rate a class"><br><sub><b>Rate a class:</b> professor, details, score and comment</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/images/top-10.png" alt="Top 10"><br><sub><b>Top 10:</b> the highest-scored classes</sub></td>
    <td width="50%"><img src="docs/images/phones.png" alt="On a phone"><br><sub><b>On a phone:</b> every page is responsive</sub></td>
  </tr>
</table>

<sub>Screenshots use the dummy data from <code>./rmc-start.sh seed-db</code>.</sub>

## Tech stack

| Layer | What we use |
|---|---|
| **Frontend** | React 19 (JSX), Vite 8 (dev server and build; proxies `/api` to the backend), oxlint |
| **Backend** | Python 3.14 managed by [uv](https://docs.astral.sh/uv/), FastAPI (docs at `/docs`), SQLModel, Uvicorn. Every route goes through one shared **Controller**, then the **Service** (rules and checks), then the **Ops** classes (database). |
| **Database** | PostgreSQL on [Neon](https://neon.tech). Each developer works on their own branch, and every pull request gets a temporary preview branch through GitHub Actions. |

```
Browser ──► Vite (React) :5173 ──/api──► FastAPI :2626 (routes → Controller → Service → Ops) ──► Neon PostgreSQL
```

## Quick start

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), [Node.js](https://nodejs.org) 20.19+ or 22.13+, and [Git](https://git-scm.com). uv installs Python for you.

```bash
git clone https://github.com/createdbyct/IT326_Segfault-Society_ClassProject.git
cd IT326_Segfault-Society_ClassProject
```

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| **1. Set up** (once) | `./rmc-start.sh setup` | `.\rmc-start.ps1 setup` |
| **2. Run** | `./rmc-start.sh dev` | `.\rmc-start.ps1 dev` |

Or run `./rmc-start.sh` (Windows: `.\rmc-start.ps1`) on its own for a menu that stays open until you choose `q`: setup, start the app, run tests, change database links, create tables, reset the database, or add dummy data.

**Want something to look at?** Choose **8 (Add dummy data)**: 24 classes at 3 universities with reviews, likes and favorites. Sign in as `alex_r` (or `bri_t`, `chris_k`, `dana_m`, `eli_s`, `fay_w`) with the password `Password1!`.

Setup asks for your Neon `DATABASE_URL`: in Neon, open the project, click **Connect**, and copy the string for your branch. Then open:

- **App:** http://localhost:5173
- **API docs:** http://127.0.0.1:2626/docs

> [!NOTE]
> These are shell scripts, so run them as `./rmc-start.sh` (or `bash rmc-start.sh`), not with `python`.
> If it won't run on macOS / Linux, run `chmod +x rmc-start.sh` once.

For everything else (adding tables, packages, resetting your database branch, troubleshooting), see the **[developer guide](docs/DEVELOPMENT.md)**.

## Project structure

```
backend/                FastAPI + SQLModel API (port 2626)
  src/routes.py         the API routes; each one calls the shared Controller
  src/controller.py     Controller → src/service.py (rules) → src/operations/ (database)
  src/models/           database tables (Account, Course, Review, ...)
  src/testing/          pytest tests (./rmc-start.sh test)
  init_db.py            create tables · reset_db.py  reset / wipe · seed_db.py  dummy data
frontend/               React + Vite app (port 5173); src/api/ is the only code that calls the backend
.github/workflows/      Neon preview branch per pull request
rmc-start.sh / .ps1     one script for everything (menu: setup, dev, test, database, dummy data)
scripts/                the setup, dev, test and db-links scripts the menu runs
docs/                   developer guide, README images, frontend features not in the backend yet
```

## Project status

- [x] Brand and design system (the "Cutting Mat" look: green grid, ruler yellow, bold white)
- [x] Page designs for every screen
- [x] Dev environment: uv, Vite proxy, one `rmc-start` script with a menu
- [x] Neon database with per-developer and per-PR branches
- [x] Accounts, classes, professors, universities, reviews, likes and favorites, with tests
- [x] API through one Controller, with sign-in
- [x] Frontend pages connected to the API (all 28 use cases)
- [ ] Deployment

Features the first page designs had that the backend doesn't support yet are listed in [docs/frontend_features_not_in_backend.txt](docs/frontend_features_not_in_backend.txt).

## Team

**Segfault Society**, IT 326.

| | |
|---|---|
| **Sam Mate** | Project Manager · Grad Student |
| **Brij Kamleshbhai Patel** | Grad Student |
| **Christian Taylor** | |
| **Hayden Pyles** | |
| **Karsten Tisdale** | |

## Contributing (team)

1. Branch off `main`: `git checkout -b dev-yourname`.
2. Commit small, clear changes. Commit `uv.lock` and `package-lock.json` when dependencies change.
3. Open a pull request. A temporary Neon database branch is created for it automatically and deleted when the PR closes.
4. Never commit `backend/.env`. It holds the database password and is already in `.gitignore`.

---

<sub>Rate My Classes is a student project for IT 326. It is not affiliated with any university. Class names, scores and reviews in screenshots are sample data.</sub>

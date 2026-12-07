# Rate My Classes — web app (Vite + React)

A home page plus all ten pages in the Cutting Mat design: search, class page, top 10, bottom 10, write a review, add a class, sign up (plus sign in), account, edit account and favorites.

It talks to the FastAPI backend in `../backend`. Only one file talks to the server.

## Run it

```bash
npm install
npm run dev        # http://localhost:5173
npm run build      # production build → dist/
npm run preview    # serve dist/ locally
```

Node 20.19+ or 22.13+. The easiest way to run it is `./rmc-start.sh dev` from the project root, which starts the backend too.

## Connect to the backend

`npm run dev` forwards `/api/...` to the backend on `http://127.0.0.1:2626` (see `vite.config.js`), so no setup is needed locally. For a deployed site, set `VITE_API_URL` to the backend's URL (it defaults to `/api`).

The pieces:

- **`src/api/client.js`** is the only file that calls `fetch`. It sends the sign-in token as `Authorization: Bearer <token>` and turns FastAPI's `{ "detail": ... }` errors into readable messages.
- **`src/api/index.js`** has one function per backend route, and converts the backend's snake_case JSON into the camelCase objects the pages use.
- **`src/api/types.js`** documents those objects.
- **`src/lib/rules.js`** repeats the backend's username / password / email rules so forms catch mistakes before submitting.

### Routes used

Every route goes through the backend's Controller (`backend/src/routes.py`). Swagger at `http://localhost:2626/docs` shows the details.

| Method | Path | Used by |
|---|---|---|
| POST | `/auth/signup` · `/auth/signin` · `/auth/signout` | Sign up / in / out (sign up then signs in, since it returns no token) |
| GET · PATCH · DELETE | `/me` | Account, edit account (PATCH needs `old_password`; DELETE needs `password`) |
| GET | `/classes?code&university` | Search (code matches any part of the course code or name), pick a class to review, "Is it already here?" |
| GET · POST | `/classes/:id` · `/classes` | Class page, add class (`{ code, name, university }`; the university must already exist) |
| PUT · DELETE | `/classes/:id` | Edit class / Delete class on the class page (only the account that added it, `created_by_account_id`) |
| GET | `/rankings/top` · `/rankings/bottom` | Top 10 / Bottom 10, home page |
| GET · POST | `/professors?name&university` · `/professors` | Review form (find the professor, or add them) |
| POST | `/universities` | Add class and review form (add a university that isn't listed) |
| GET | `/classes/:id/reviews?semester&year&grade&textbook&attendance&professor&rating` | Class page, finding your own review |
| GET | `/classes/:id/reviews/by-likes` | Class page "Most liked" |
| POST | `/classes/:id/reviews` | Write review |
| PATCH · DELETE | `/reviews/:id` | Edit (rating + comment) / delete your review |
| POST · DELETE | `/reviews/:id/like` · `/reviews/:id/dislike` | Review cards (POST votes, DELETE takes the vote back) |
| GET | `/me/reviews` | Account page (the reviews you wrote, newest first, with each class) |
| GET · PUT · DELETE | `/me/favorites` · `/me/favorites/:classId` | Favorites, bookmark buttons; PUT `/me/favorites` with the whole list is how Swap works |

How the pages treat the data:

- Classes come with `review_count` and the `university` name. Until a class has a review, the pages show "Not enough scores yet" instead of its 0.0 rating.
- Your own reviews are the ones whose `account_id` matches yours; they get Edit and Delete buttons on the class page.
- Reviews come with `likes`, `dislikes`, `liked_by_me` and `disliked_by_me` (the last two only when you're signed in).
- Features the backend doesn't have yet (titles, departments, tags, stats, ...) were taken out. The list of them is in `docs/frontend_features_not_in_backend.txt`.

## Home page hero

The site uses the question hero (`src/components/heroes/QuestionHero.jsx`). The ruler, board and deck heroes are still in that folder but switched off in `index.js`, because they need departments and recent reviews the backend doesn't send yet (class names and review counts now exist).

## About page

- **About page:** team names, roles and links live in `src/content/about.js`. Edit them there; the page code doesn't need to change.

## Deploy

This is a single-page app, so the host must serve `index.html` for every route.

- **Vercel:** works as is (`vercel.json` is included). Build command `npm run build`, output folder `dist`.
- **Netlify / Cloudflare Pages:** `public/_redirects` handles routing. Same build settings.
- **Nginx (e.g. on a Pi):** copy `dist/` over and add `try_files $uri /index.html;` to the location block.
- **Sub-path:** to serve from something like `/rmc/`, add `base: '/rmc/'` to `vite.config.js`.

Set the `VITE_*` variables in your host's dashboard. They're read at build time.

## Where things are

```
src/
  api/            client.js (fetch), index.js (routes), types.js (shapes)
  lib/            rules.js (form rules), reviewFields.js (semesters, grades), useApi, format, toast
  components/rmc/ design-system components: Button, ScoreRuler, TickMeter, Tag, StatRow, CourseCard, ReviewCard
  components/     Layout (header/footer), States (loading/empty/error), FavoriteButton
  pages/          one file per page (AddClass.jsx is also the Edit class page)
  styles/         tokens.css (colours, type), components.css (design system), app.css (page layout)
  auth/           signed-in user + route guard
```

**Brand rules:**

- Text on the green mat sits on a panel or inside `.rmc-fade`.
- Blade Orange (`--blade`) is only for the score marker, never for text.
- Use `--blade-text` for warnings.

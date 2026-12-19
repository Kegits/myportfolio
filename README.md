# Kelvin Gakuo — GitHub Portfolio (Django)

A modern, interactive Django portfolio that **syncs projects from GitHub** (`github.com/Kegits`) and shows them as filterable, searchable cards with live-demo links and a details modal.

## Features
- **GitHub sync** — every public, non-fork repository of `GITHUB_USERNAME` is pulled from the GitHub API into the `Project` model. Data auto-refreshes when older than 6 hours and falls back to a built-in project list if GitHub is unreachable.
- **Modern UI** — dark glass theme, animated aurora background, cursor glow, typing role text, animated counters, scroll reveals, hover spotlight and a language marquee. Respects `prefers-reduced-motion`.
- **Interactive projects** — live search, language filter chips, "Live demo" filter, sort (featured / recent / name), "show more" pagination and a details modal (double-click a card or press "Details").
- **Admin** — manage, feature, hide projects and trigger a sync from Django admin.
- **Management command** — `python manage.py sync_github [--force] [--username NAME]`.
- **Auto-update** — open pages check `/version/` every 60 seconds and reload by themselves when GitHub data changes, a demo link changes, or a new Vercel deploy goes live. GitHub projects are re-synced every 30 minutes. With `VERCEL_TOKEN` set, live demo links are also pulled from Vercel. Live data is kept in memory, so updates show even when the database is read-only.
- **Deploy ready** — `vercel.json`, `api/index.py`, WhiteNoise static files, optional Postgres via `DATABASE_URL`.

## Local setup
```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # set SECRET_KEY and optionally GITHUB_TOKEN
python manage.py migrate
python manage.py sync_github       # pull repos from GitHub now
python manage.py collectstatic --noinput
python manage.py runserver 8000
```

## Environment variables
| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Django secret key (required in production) |
| `DEBUG` | `True` for local development, `False` in production |
| `GITHUB_USERNAME` | GitHub user to sync (default: `Kegits`) |
| `GITHUB_TOKEN` | Optional read-only GitHub token. Raises the API limit from 60 to 5000 requests/hour and avoids rate-limit failures. |
| `VERCEL_TOKEN` | Optional Vercel token. Pulls each project's current production URL from Vercel and updates demo links when they change. |
| `VERCEL_TEAM_ID` | Optional. Set only if your Vercel projects belong to a team. |
| `DATABASE_URL` | Optional PostgreSQL URL for production |

## Prefilled data
- Name: Kelvin Gakuo
- GitHub: https://github.com/Kegits
- Email: hansaxel192@gmail.com

## Deploy to Vercel
1. Push this folder to GitHub (`https://github.com/Kegits/myportfolio`).
2. Import the repo on Vercel.
3. Set environment variables: `SECRET_KEY`, `DEBUG=False`, `GITHUB_USERNAME=Kegits`, `GITHUB_TOKEN` (recommended), `VERCEL_TOKEN` (for auto-updating demo links), `DATABASE_URL` (optional).
4. Build command: `python manage.py collectstatic --noinput && python manage.py migrate --noinput` (repos sync automatically on the first page load)
5. Deploy.

### Auto-deploy and auto-update
- Vercel redeploys by itself when the GitHub repo is connected in the Vercel project settings. Push to `main` and the new code goes live.
- If Vercel is not connected to GitHub: create a Deploy Hook in Vercel (Project → Settings → Git → Deploy Hooks), copy its URL, and add it as a GitHub repo secret named `VERCEL_DEPLOY_HOOK`. The workflow in `.github/workflows/auto-deploy.yml` then triggers a deploy on every push to `main`. Do not set this secret if Vercel already deploys on push, or you get two deploys.
- Open pages auto-reload when a new deploy is live (commit hash changes) or when the GitHub project list changes.

See `DEPLOY_NOTES.txt` for production notes.

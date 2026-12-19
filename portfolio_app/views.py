import hashlib
import json
import logging

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from .github_sync import get_live_projects, sync_projects
from .models import Project

logger = logging.getLogger(__name__)

LANGUAGE_COLORS = {
    "Python": "#3572A5",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Jupyter Notebook": "#DA5B0B",
    "R": "#198CE7",
    "C++": "#f34b7d",
    "Java": "#b07219",
    "SQL": "#e38c00",
}

# Shown when GitHub cannot be reached and the database is still empty.
FALLBACK_PROJECTS = [
    {"name": "R-project", "url": "https://github.com/Kegits/R-project",
     "homepage": "https://r-project-lyart.vercel.app", "language": "Python",
     "description": "Data app deployed on Vercel."},
    {"name": "Car-Prediction-Kaggle-", "url": "https://github.com/Kegits/Car-Prediction-Kaggle-",
     "homepage": "https://car-prediction-kaggle.vercel.app", "language": "Jupyter Notebook",
     "description": "Car price prediction model with a live web demo."},
    {"name": "stat_app", "url": "https://github.com/Kegits/stat_app",
     "homepage": "https://stat-app-nine.vercel.app", "language": "Python",
     "description": "Statistics web app deployed on Vercel."},
    {"name": "kegit_blog_app", "url": "https://github.com/Kegits/kegit_blog_app",
     "homepage": "https://kegit-blog-app.vercel.app", "language": "JavaScript",
     "description": "Blog application with a live demo."},
    {"name": "myportfolio", "url": "https://github.com/Kegits/myportfolio",
     "homepage": "https://myportfolio-seven-lilac-12.vercel.app", "language": "JavaScript",
     "description": "Portfolio site source code."},
    {"name": "restaurant_website", "url": "https://github.com/Kegits/restaurant_website",
     "homepage": "https://restaurant-website-coral.vercel.app", "language": "HTML",
     "description": "Restaurant landing page."},
    {"name": "great_animation", "url": "https://github.com/Kegits/great_animation",
     "homepage": "https://great-animation.vercel.app", "language": "JavaScript",
     "description": "Animation experiment in the browser."},
    {"name": "bird_game", "url": "https://github.com/Kegits/bird_game",
     "homepage": "https://bird-game-nu.vercel.app", "language": "JavaScript",
     "description": "Small browser game."},
]


def _sync_safely():
    try:
        sync_projects()
    except Exception as exc:  # network errors, rate limits, read-only database
        logger.warning("GitHub sync skipped: %s", exc)


def _load_projects():
    try:
        db_projects = list(Project.objects.all())
    except Exception as exc:  # e.g. database missing or read-only on a serverless host
        logger.warning("Database read failed: %s", exc)
        db_projects = []

    # Prefer the latest live GitHub + Vercel data. Keep admin hide/feature choices.
    live = get_live_projects()
    if live:
        by_repo = {p.repo_name: p for p in db_projects}
        merged = []
        for item in live:
            row = by_repo.get(item["repo_name"])
            if row is not None:
                if row.is_hidden:
                    continue
                if row.is_featured:
                    item["is_featured"] = True
            merged.append(item)
        if merged:
            return merged

    if db_projects:
        return [p for p in db_projects if not p.is_hidden]

    # First load without network access: show the built-in list.
    return [
        {**item, "repo_name": item["name"], "topics": [], "stars": 0, "forks": 0,
         "is_featured": bool(item.get("homepage")), "display_name": item["name"].replace("_", " ")}
        for item in FALLBACK_PROJECTS
    ]


def _field(project, key, default=""):
    if isinstance(project, dict):
        return project.get(key, default)
    return getattr(project, key, default)


def _projects_fingerprint(projects):
    """Short hash of the project data shown on the page."""
    rows = []
    for project in projects:
        pushed = _field(project, "pushed_at", None)
        rows.append([
            _field(project, "name"),
            _field(project, "url"),
            _field(project, "homepage"),
            _field(project, "description"),
            _field(project, "language"),
            _field(project, "topics", []) or [],
            _field(project, "stars", 0) or 0,
            _field(project, "forks", 0) or 0,
            pushed.isoformat() if hasattr(pushed, "isoformat") else (pushed or ""),
        ])
    rows.sort(key=lambda row: str(row[0]))
    raw = json.dumps(rows, sort_keys=True).encode("utf-8")
    return hashlib.sha1(raw).hexdigest()[:12]


@require_GET
def version(request):
    """Tell open pages the deploy version and the current project data hash."""
    _sync_safely()
    response = JsonResponse({
        "version": settings.APP_VERSION,
        "data": _projects_fingerprint(_load_projects()),
    })
    response["Cache-Control"] = "no-store"
    return response


def home(request):
    _sync_safely()
    projects = _load_projects()

    languages = sorted({_field(p, "language") for p in projects if _field(p, "language")})
    featured = [p for p in projects if _field(p, "homepage")]
    live_demos = len(featured)

    for project in projects:
        color = LANGUAGE_COLORS.get(_field(project, "language"), "#8b5cf6")
        if isinstance(project, dict):
            project["color"] = color
        else:
            project.color = color

    context = {
        "name": "Kelvin Gakuo",
        "title": "Data Engineer & Web Developer",
        "bio": "I build data-driven web apps, machine learning demos and interactive sites. "
               "Here is a live view of my public GitHub work.",
        "avatar": "https://avatars.githubusercontent.com/u/56023996?v=4",
        "location": "Nairobi, Kenya",
        "github_username": settings.GITHUB_USERNAME,
        "projects": projects,
        "languages": languages,
        "stats": {
            "repos": len(projects),
            "demos": live_demos,
            "languages": len(languages),
        },
        "links": {
            "github": f"https://github.com/{settings.GITHUB_USERNAME}",
            "email": "https://mail.google.com/mail/?view=cm&fs=1&to=hansaxel192@gmail.com",
            "email_address": "hansaxel192@gmail.com",
        },
        "app_version": settings.APP_VERSION,
        "data_version": _projects_fingerprint(projects),
    }
    return render(request, "portfolio_app/index.html", context)

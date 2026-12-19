"""Sync public GitHub repositories into the Project model."""

import logging
import threading
from datetime import timedelta

import requests
from django.conf import settings
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .models import Project

logger = logging.getLogger(__name__)

API_URL = "https://api.github.com/users/{username}/repos"
# Pull GitHub changes into the site at most this often.
SYNC_INTERVAL = timedelta(minutes=30)

# Throttle retries inside one server process, even when the database cannot save.
_last_attempt = None

# Latest live snapshot (GitHub repos + Vercel links). Used when the database is
# empty or read-only, e.g. on a serverless host without a database URL.
_live_projects = None
_live_lock = threading.Lock()


def _headers():
    headers = {"Accept": "application/vnd.github+json"}
    token = getattr(settings, "GITHUB_TOKEN", "")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _clean_description(repo):
    desc = (repo.get("description") or "").strip()
    if desc:
        return desc
    language = repo.get("language")
    name = repo["name"].replace("_", " ").replace("-", " ").strip()
    if language:
        return f"{name} — a {language} project. Open the repository to see the code and README."
    return f"{name} — open the repository to see the code and README."


def get_live_projects():
    """Return a copy of the latest live project list, or None."""
    with _live_lock:
        if not _live_projects:
            return None
        return [dict(project) for project in _live_projects]


def fetch_repos(username=None):
    username = username or settings.GITHUB_USERNAME
    response = requests.get(
        API_URL.format(username=username),
        params={"per_page": 100, "sort": "updated"},
        headers=_headers(),
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


def _sync_vercel_links():
    """Update demo links from Vercel production URLs."""
    if not getattr(settings, "VERCEL_TOKEN", ""):
        return
    try:
        from .vercel_sync import apply_links_to_snapshot, fetch_vercel_links, update_db_links

        links = fetch_vercel_links()
        if not links:
            return
        changed = apply_links_to_snapshot(_live_projects, links)
        try:
            changed += update_db_links(links)
        except Exception as exc:
            logger.warning("Could not save Vercel links to the database: %s", exc)
        if changed:
            logger.info("Updated %s demo links from Vercel", changed)
    except Exception as exc:  # network errors, bad token, API changes
        logger.warning("Vercel link sync skipped: %s", exc)


def sync_projects(username=None, force=False):
    """Pull repositories from GitHub and upsert them.

    Returns the number of synced repositories. Does nothing when the last
    sync is still fresh, unless force is true.
    """
    global _last_attempt, _live_projects
    now = timezone.now()
    if not force and _last_attempt and now - _last_attempt < SYNC_INTERVAL:
        return 0
    try:
        latest = Project.objects.order_by("-updated_at").values_list("updated_at", flat=True).first()
    except Exception:
        latest = None
    if not force and latest and now - latest < SYNC_INTERVAL:
        _last_attempt = now
        return 0

    _last_attempt = now
    repos = fetch_repos(username)

    snapshot = []
    for repo in repos:
        if repo.get("fork"):
            continue
        pushed = parse_datetime(repo.get("pushed_at") or "") if repo.get("pushed_at") else None
        homepage = (repo.get("homepage") or "").strip()
        if homepage and not homepage.startswith(("http://", "https://")):
            homepage = "https://" + homepage
        if not homepage.startswith(("http://", "https://")):
            homepage = ""
        snapshot.append({
            "name": repo["name"],
            "repo_name": repo["name"],
            "url": repo["html_url"],
            "homepage": homepage,
            "description": _clean_description(repo),
            "language": repo.get("language") or "",
            "topics": repo.get("topics") or [],
            "stars": repo.get("stargazers_count") or 0,
            "forks": repo.get("forks_count") or 0,
            "pushed_at": pushed,
            "is_featured": bool(homepage),
            "is_hidden": False,
            "display_name": repo["name"].replace("_", " ").replace("-", " ").strip(),
        })
    snapshot.sort(key=lambda p: (
        p["is_featured"],
        -(p["pushed_at"].timestamp() if p["pushed_at"] else 0),
        p["name"],
    ))

    with _live_lock:
        _live_projects = snapshot

    # Save to the database. On a read-only host this fails; the live snapshot is still used.
    count = len(snapshot)
    try:
        for item in snapshot:
            Project.objects.update_or_create(
                repo_name=item["repo_name"],
                defaults={
                    "name": item["name"],
                    "url": item["url"],
                    "homepage": item["homepage"],
                    "description": item["description"],
                    "language": item["language"],
                    "topics": item["topics"],
                    "stars": item["stars"],
                    "forks": item["forks"],
                    "pushed_at": item["pushed_at"],
                },
            )

        # Hide repositories that were deleted on GitHub.
        names = {p["name"] for p in snapshot}
        Project.objects.filter(repo_name__isnull=False).exclude(repo_name__in=names).update(is_hidden=True)
    except Exception as exc:
        logger.warning("Could not save projects to the database: %s", exc)

    _sync_vercel_links()
    logger.info("Synced %s GitHub repositories for %s", count, username or settings.GITHUB_USERNAME)
    return count

"""Sync public GitHub repositories into the Project model."""

import logging
from datetime import timedelta

import requests
from django.conf import settings
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .models import Project

logger = logging.getLogger(__name__)

API_URL = "https://api.github.com/users/{username}/repos"
SYNC_INTERVAL = timedelta(hours=6)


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


def sync_projects(username=None, force=False):
    """Pull repositories from GitHub and upsert them.

    Returns the number of synced repositories. Does nothing when the last
    sync is still fresh, unless force is true.
    """
    try:
        latest = Project.objects.order_by("-updated_at").values_list("updated_at", flat=True).first()
    except Exception:
        latest = None
    if not force and latest and timezone.now() - latest < SYNC_INTERVAL:
        return 0

    repos = fetch_repos(username)
    count = 0
    for repo in repos:
        if repo.get("fork"):
            continue
        pushed = parse_datetime(repo.get("pushed_at") or "") if repo.get("pushed_at") else None
        homepage = (repo.get("homepage") or "").strip()
        if homepage and not homepage.startswith(("http://", "https://")):
            homepage = "https://" + homepage
        Project.objects.update_or_create(
            repo_name=repo["name"],
            defaults={
                "name": repo["name"],
                "url": repo["html_url"],
                "homepage": homepage if homepage.startswith(("http://", "https://")) else "",
                "description": _clean_description(repo),
                "language": repo.get("language") or "",
                "topics": repo.get("topics") or [],
                "stars": repo.get("stargazers_count") or 0,
                "forks": repo.get("forks_count") or 0,
                "pushed_at": pushed,
            },
        )
        count += 1

    # Hide repositories that were deleted on GitHub.
    names = {r["name"] for r in repos}
    try:
        Project.objects.filter(repo_name__isnull=False).exclude(repo_name__in=names).update(is_hidden=True)
    except Exception as exc:
        logger.warning("Could not hide deleted repositories: %s", exc)
    logger.info("Synced %s GitHub repositories for %s", count, username or settings.GITHUB_USERNAME)
    return count

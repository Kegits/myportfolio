"""Pull live website links from Vercel and match them to GitHub projects."""

import logging
import re
from urllib.parse import urlparse

import requests
from django.conf import settings

from .models import Project

logger = logging.getLogger(__name__)

API_URL = "https://api.vercel.com/v9/projects"


def _normalize(name):
    """Make 'kegit_blog_app' and 'kegit-blog-app' compare equal."""
    return re.sub(r"[^a-z0-9]+", "", (name or "").lower())


def _pick_alias(project):
    """Return the best production URL for a Vercel project."""
    production = (project.get("targets") or {}).get("production") or {}
    aliases = [a for a in (production.get("alias") or []) if isinstance(a, str) and a]

    if not aliases:
        # Newer API shape: alias entries are objects with a domain and a target.
        for entry in project.get("alias") or []:
            if (
                isinstance(entry, dict)
                and entry.get("domain")
                and (entry.get("target") or "").upper() == "PRODUCTION"
            ):
                aliases.append(entry["domain"])

    if not aliases:
        for deployment in project.get("latestDeployments") or []:
            if not isinstance(deployment, dict):
                continue
            aliases.extend(a for a in deployment.get("alias") or [] if isinstance(a, str) and a)
            if aliases:
                break

    if not aliases:
        return ""

    # Prefer custom domains, then the shortest name.
    aliases.sort(key=lambda a: (a.endswith(".vercel.app"), len(a), a))
    return "https://" + aliases[0]


def fetch_vercel_links(token=None, team_id=None):
    """Return a dict of normalized project/repo name -> production URL."""
    token = token or getattr(settings, "VERCEL_TOKEN", "")
    team_id = team_id or getattr(settings, "VERCEL_TEAM_ID", "")
    if not token:
        return {}

    params = {"limit": 100}
    if team_id:
        params["teamId"] = team_id

    response = requests.get(
        API_URL,
        params=params,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        timeout=15,
    )
    response.raise_for_status()

    links = {}
    for project in response.json().get("projects") or []:
        url = _pick_alias(project)
        if not url:
            continue

        keys = set()
        link = project.get("link") or {}
        repo = link.get("repo") or link.get("repoName") or ""
        if repo:
            keys.add(_normalize(str(repo).split("/")[-1]))
        if project.get("name"):
            keys.add(_normalize(project["name"]))
        for key in keys:
            if key:
                links[key] = url
    return links


def _should_replace(current, target):
    """Keep custom domains. Update empty links and old *.vercel.app links."""
    current = (current or "").strip()
    if not current:
        return True
    if current == target:
        return False
    try:
        host = (urlparse(current).hostname or "").lower()
    except ValueError:
        host = ""
    return host.endswith(".vercel.app")


def apply_links_to_snapshot(projects, links):
    """Update the in-memory project list. Returns the number of changed links."""
    changed = 0
    for project in projects or []:
        target = links.get(_normalize(project.get("repo_name") or project.get("name")))
        if target and _should_replace(project.get("homepage"), target):
            project["homepage"] = target
            project["is_featured"] = True
            changed += 1
    return changed


def update_db_links(links):
    """Update stored links. Returns the number of changed links."""
    changed = 0
    for project in Project.objects.all():
        target = links.get(_normalize(project.repo_name or project.name))
        if target and _should_replace(project.homepage, target):
            project.homepage = target
            project.save(update_fields=["homepage", "updated_at"])
            changed += 1
    return changed

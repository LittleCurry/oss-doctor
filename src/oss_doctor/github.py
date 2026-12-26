"""Optional public GitHub metadata checks, independent of local scoring."""

import json
import re
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def _get(url: str) -> dict:
    request = Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "oss-doctor"})
    try:
        with urlopen(request, timeout=10) as response:
            data = json.loads(response.read(1024 * 1024))
    except HTTPError as exc:
        if exc.code in (403, 429):
            raise ValueError("GitHub denied the request or rate-limited it. Try again later.") from exc
        if exc.code == 404:
            raise ValueError("GitHub resource not found. Check the name and public visibility.") from exc
        raise ValueError(f"GitHub returned HTTP {exc.code}. Try again later.") from exc
    except (HTTPException, OSError) as exc:
        raise ValueError("Could not reach GitHub. Check your connection and retry.") from exc
    except (ValueError, RecursionError) as exc:
        raise ValueError("Invalid JSON from GitHub. Try again later.") from exc
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object from GitHub.")
    return data


def metadata(repository: str) -> str:
    name = repository.partition("/")[2]
    if name in (".", "..") or not re.fullmatch(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+", repository):
        raise ValueError("Use a public GitHub repository name in OWNER/REPO form.")

    url = f"https://api.github.com/repos/{repository}"
    repo = _get(url)
    topics = repo.get("topics")
    discussions = repo.get("has_discussions")
    if (
        not isinstance(topics, list)
        or not all(isinstance(t, str) and t.strip() for t in topics)
        or not isinstance(discussions, bool)
        or any(repo.get(k) is not None and not isinstance(repo[k], str) for k in ("description", "homepage"))
    ):
        raise ValueError("Unexpected repository metadata from GitHub.")

    lines = [f"GitHub metadata for {repository} (unscored)"]
    if (repo.get("description") or "").strip():
        lines.append("Description present.")
    else:
        lines.append("Add a short description in About explaining who the project helps.")
    if topics:
        lines.append(f"Topics present ({len(topics)}).")
    else:
        lines.append("Add topics in About for the main language and use case.")
    if (repo.get("homepage") or "").strip():
        lines.append("Homepage present.")
    else:
        lines.append("Consider linking the project site or documentation in About.")
    lines.append("Discussions enabled." if discussions else "Discussions disabled.")

    # The community profile may be unavailable even for a public repository.
    try:
        profile = _get(url + "/community/profile")
        health = profile.get("health_percentage")
        if type(health) is not int or not 0 <= health <= 100:
            raise ValueError("Unexpected community profile from GitHub.")
        lines.append(f"GitHub community profile completeness: {health}%.")
    except ValueError as exc:
        lines.append(f"Community profile unavailable. {exc}")
    return "\n".join(lines)

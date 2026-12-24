# fetchers/wakatime_fetcher.py -- Fetch public WakaTime coding stats for a user.
# Import as: from fetchers.wakatime_fetcher import fetch_wakatime

from __future__ import annotations

from typing import Any

import os
import re
import urllib.parse

from common.http_client import rest_get

# api_domain is user-controlled; only these hosts may be fetched (SSRF guard).
# Self-hosted Wakapi hosts can be added via the WAKATIME_API_DOMAINS env var
# (comma-separated).
_DEFAULT_DOMAINS = {"wakatime.com"}
_USERNAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._@-]{0,63}$")


def _allowed_domains() -> set[str]:
    extra = os.environ.get("WAKATIME_API_DOMAINS", "")
    return _DEFAULT_DOMAINS | {d.strip().lower() for d in extra.split(",") if d.strip()}


def fetch_wakatime(
    username: str,
    *,
    api_domain: str = "wakatime.com",
) -> dict[str, Any]:
    """Fetch public WakaTime coding stats for a user.

    Calls the WakaTime public stats endpoint. The user must have enabled
    public statistics in their WakaTime profile settings.

    Args:
        username: WakaTime username (not GitHub username).
        api_domain: WakaTime API domain. Override for self-hosted Wakapi
            instances (e.g. "wakapi.example.com").

    Returns:
        The ``data`` object from the WakaTime API response, which contains
        keys such as: languages (list), total_seconds, human_readable_total,
        daily_average, best_day, editors, operating_systems, etc.

    Raises:
        ValueError: api_domain not allowlisted or username malformed.
        GitHubError: Propagated from rest_get on non-200 HTTP responses.
            (WakaTime uses the same HTTP error shape for rate limits / auth.)
    """
    if api_domain.lower() not in _allowed_domains():
        raise ValueError(f"api_domain '{api_domain}' is not allowed on this instance.")
    if not _USERNAME_RE.match(username):
        raise ValueError("Invalid WakaTime username.")
    url = f"https://{api_domain.lower()}/api/v1/users/{urllib.parse.quote(username, safe='')}/stats"
    response: dict[str, Any] = rest_get(
        url,
        token="",
        params={"is_including_today": "true"},
    )
    return response["data"]

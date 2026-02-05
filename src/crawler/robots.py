"""Robots.txt checking."""

import logging

import httpx
from protego import Protego

logger = logging.getLogger("canmed.crawler.robots")

_robots_cache: dict[str, Protego | None] = {}


async def fetch_robots(client: httpx.AsyncClient, base_url: str) -> Protego | None:
    """Fetch and parse robots.txt for a domain. Cached per domain root."""
    from src.crawler.url_utils import get_domain_from_url

    domain = get_domain_from_url(base_url)
    if domain in _robots_cache:
        return _robots_cache[domain]

    robots_url = f"https://{domain}/robots.txt"
    try:
        resp = await client.get(robots_url, timeout=10)
        if resp.status_code == 200:
            rp = Protego.parse(resp.text)
            _robots_cache[domain] = rp
            return rp
    except Exception:
        logger.debug("Could not fetch robots.txt for %s", domain)

    _robots_cache[domain] = None
    return None


def is_allowed(rp: Protego | None, url: str, user_agent: str) -> bool:
    """Return True if the URL is allowed by robots.txt (or if no robots.txt)."""
    if rp is None:
        return True
    return rp.can_fetch(url, user_agent)


def clear_cache() -> None:
    _robots_cache.clear()

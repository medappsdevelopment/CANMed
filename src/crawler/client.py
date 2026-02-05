"""HTTP client wrapper with retries, timeouts, and rate limiting."""

import asyncio
import logging
import time

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from src.config import settings

logger = logging.getLogger("canmed.crawler.client")


class CrawlerClient:
    """Async HTTP client with per-domain rate limiting."""

    def __init__(self):
        self._domain_last_request: dict[str, float] = {}
        self._lock = asyncio.Lock()
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self):
        self._client = httpx.AsyncClient(
            headers={
                "User-Agent": settings.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-CA,en;q=0.9,fr-CA;q=0.8",
            },
            timeout=httpx.Timeout(settings.request_timeout),
            follow_redirects=True,
            max_redirects=5,
        )
        return self

    async def __aexit__(self, *args):
        if self._client:
            await self._client.aclose()

    async def _rate_limit(self, domain: str) -> None:
        async with self._lock:
            last = self._domain_last_request.get(domain, 0.0)
            elapsed = time.monotonic() - last
            wait = settings.rate_limit_per_domain - elapsed
            if wait > 0:
                await asyncio.sleep(wait)
            self._domain_last_request[domain] = time.monotonic()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.TransportError, httpx.TimeoutException)),
    )
    async def fetch(self, url: str, domain: str | None = None) -> httpx.Response | None:
        """Fetch a URL with rate limiting and retries. Returns None on non-retryable errors."""
        if not url.startswith("https://"):
            logger.warning("Skipping non-HTTPS URL: %s", url)
            return None

        if self._client is None:
            raise RuntimeError("Client not initialized. Use async with CrawlerClient().")

        if domain is None:
            from src.crawler.url_utils import get_domain_from_url
            domain = get_domain_from_url(url)

        await self._rate_limit(domain)

        logger.debug("Fetching %s", url)
        resp = await self._client.get(url)

        if resp.status_code == 200:
            return resp
        elif resp.status_code in (403, 429, 500, 502, 503, 504):
            logger.warning("HTTP %d for %s", resp.status_code, url)
            return None
        else:
            logger.info("HTTP %d for %s (skipping)", resp.status_code, url)
            return None

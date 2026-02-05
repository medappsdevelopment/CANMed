"""Orchestrates fetching multiple pages for a single school using BFS with link scoring."""

import logging
from dataclasses import dataclass, field

from src.config import settings
from src.crawler.client import CrawlerClient
from src.crawler.html_cleaner import extract_clean_text, extract_links, extract_title
from src.crawler.link_scorer import score_link
from src.crawler.robots import fetch_robots, is_allowed
from src.crawler.url_utils import canonicalize_url, is_same_domain

logger = logging.getLogger("canmed.crawler.fetcher")


@dataclass
class FetchedPage:
    url: str
    title: str
    clean_text: str
    raw_html: str
    depth: int
    link_score: float = 0.0


@dataclass
class PageFetcher:
    """BFS crawler scoped to one school's domain."""

    domain: str
    start_url: str
    client: CrawlerClient
    max_pages: int = field(default_factory=lambda: settings.max_pages_per_school)
    max_depth: int = field(default_factory=lambda: settings.crawl_depth_limit)

    async def crawl(self) -> list[FetchedPage]:
        """Crawl starting from start_url, following scored internal links."""
        visited: set[str] = set()
        pages: list[FetchedPage] = []

        # Fetch robots.txt
        rp = await fetch_robots(self.client._client, self.start_url)

        # BFS frontier: (url, depth, score)
        frontier: list[tuple[str, int, float]] = [
            (canonicalize_url(self.start_url), 0, 1.0)
        ]

        while frontier and len(pages) < self.max_pages:
            # Sort by score descending so highest-priority pages are fetched first
            frontier.sort(key=lambda x: x[2], reverse=True)
            url, depth, link_score = frontier.pop(0)

            if url in visited:
                continue
            visited.add(url)

            # robots.txt check
            if not is_allowed(rp, url, settings.user_agent):
                logger.debug("Blocked by robots.txt: %s", url)
                continue

            resp = await self.client.fetch(url, domain=self.domain)
            if resp is None:
                continue

            content_type = resp.headers.get("content-type", "")
            if "text/html" not in content_type and "application/xhtml" not in content_type:
                logger.debug("Skipping non-HTML content at %s", url)
                continue

            html = resp.text
            title = extract_title(html)
            clean = extract_clean_text(html)
            pages.append(
                FetchedPage(
                    url=url,
                    title=title,
                    clean_text=clean,
                    raw_html=html,
                    depth=depth,
                    link_score=link_score,
                )
            )
            logger.info(
                "Fetched [%d/%d] depth=%d score=%.2f  %s",
                len(pages),
                self.max_pages,
                depth,
                link_score,
                url,
            )

            # Discover internal links if within depth limit
            if depth < self.max_depth:
                raw_links = extract_links(html, url)
                for link_url, anchor in raw_links:
                    link_url = canonicalize_url(link_url)
                    if link_url in visited:
                        continue
                    if not is_same_domain(link_url, self.domain):
                        continue
                    ls = score_link(link_url, anchor)
                    if ls > 0.0:
                        frontier.append((link_url, depth + 1, ls))

        logger.info(
            "Crawl complete for domain=%s: %d pages fetched", self.domain, len(pages)
        )
        return pages

"""Scheduled and manual crawl jobs."""

import asyncio
import logging
from datetime import datetime, timezone

from src.config import settings
from src.crawler.client import CrawlerClient
from src.crawler.robots import clear_cache as clear_robots_cache
from src.db.crud import get_all_schools, get_school_by_id
from src.db.engine import get_session
from src.pipeline import process_school

logger = logging.getLogger("canmed.scheduler")


async def crawl_single_school(school_id: int, cycle_label: str | None = None) -> dict:
    """Run the crawl pipeline for a single school."""
    session = get_session()
    try:
        school = get_school_by_id(session, school_id)
        if school is None:
            logger.error("School with id=%d not found", school_id)
            return {"error": f"School {school_id} not found"}

        async with CrawlerClient() as client:
            return await process_school(school, session, client, cycle_label)
    finally:
        session.close()


async def crawl_all_schools(cycle_label: str | None = None) -> list[dict]:
    """Run the crawl pipeline for all schools sequentially."""
    clear_robots_cache()
    session = get_session()
    try:
        schools = get_all_schools(session)
        logger.info("Starting full crawl for %d schools", len(schools))
    finally:
        session.close()

    results = []
    async with CrawlerClient() as client:
        for school in schools:
            # Each school gets its own session for isolation
            s = get_session()
            try:
                # Refresh the school object in the new session
                school_obj = get_school_by_id(s, school.id)
                summary = await process_school(school_obj, s, client, cycle_label)
                results.append(summary)
            except Exception:
                logger.exception("Error processing school %s", school.name)
                results.append({
                    "school": school.name,
                    "status": "error",
                })
            finally:
                s.close()

    logger.info("Full crawl complete: %d schools processed", len(results))
    return results


def scheduled_crawl_job():
    """Entry point for the APScheduler job (sync wrapper)."""
    logger.info("Scheduled crawl triggered at %s", datetime.now(timezone.utc).isoformat())
    loop = asyncio.new_event_loop()
    try:
        results = loop.run_until_complete(crawl_all_schools())
        ok = sum(1 for r in results if r.get("status") == "ok")
        flagged = sum(1 for r in results if r.get("status") == "conflicts_flagged")
        errors = sum(1 for r in results if r.get("status") == "error")
        logger.info(
            "Scheduled crawl finished: %d ok, %d flagged, %d errors",
            ok, flagged, errors,
        )
    finally:
        loop.close()

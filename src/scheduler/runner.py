"""APScheduler-based daemon for the 72-hour crawl cycle."""

import logging

from apscheduler.schedulers.blocking import BlockingScheduler

from src.config import settings
from src.scheduler.jobs import scheduled_crawl_job

logger = logging.getLogger("canmed.scheduler")


def start_scheduler():
    """Start the blocking scheduler that runs the crawl every N hours."""
    scheduler = BlockingScheduler()
    scheduler.add_job(
        scheduled_crawl_job,
        "interval",
        hours=settings.crawl_interval_hours,
        id="crawl_all_schools",
        name=f"Crawl all schools every {settings.crawl_interval_hours}h",
        misfire_grace_time=3600,  # 1 hour grace
    )
    logger.info(
        "Scheduler started: crawl every %d hours", settings.crawl_interval_hours
    )
    # Run once immediately on start
    scheduled_crawl_job()
    scheduler.start()

"""CLI entry point: run_crawl command."""

import asyncio
import json
import logging
import sys

import click

from src.config import settings
from src.db.engine import init_db
from src.db.seed import seed_schools
from src.logging_setup import setup_logging


@click.group()
def cli():
    """Canada Premed Hub – Backend Automation CLI."""
    setup_logging()


@cli.command()
@click.option("--school-id", "-s", type=int, default=None, help="Crawl a single school by ID.")
@click.option("--all", "-a", "crawl_all", is_flag=True, default=False, help="Crawl all schools.")
@click.option("--cycle", "-c", type=str, default=None, help="Override cycle year label.")
def crawl(school_id: int | None, crawl_all: bool, cycle: str | None):
    """Run the crawl + extraction pipeline."""
    if not school_id and not crawl_all:
        click.echo("Error: specify --school-id X or --all")
        sys.exit(1)

    init_db()

    from src.scheduler.jobs import crawl_all_schools, crawl_single_school

    loop = asyncio.new_event_loop()
    try:
        if school_id:
            result = loop.run_until_complete(crawl_single_school(school_id, cycle))
            click.echo(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            results = loop.run_until_complete(crawl_all_schools(cycle))
            for r in results:
                click.echo(json.dumps(r, indent=2, ensure_ascii=False))
    finally:
        loop.close()


@cli.command()
def seed():
    """Seed the database with Canadian medical schools."""
    init_db()
    from src.db.engine import get_session
    session = get_session()
    try:
        count = seed_schools(session)
        click.echo(f"Seeded {count} new school(s).")
    finally:
        session.close()


@cli.command()
def scheduler():
    """Start the recurring crawl scheduler (every 72 hours)."""
    init_db()
    from src.db.engine import get_session
    from src.db.seed import seed_schools
    session = get_session()
    try:
        seed_schools(session)
    finally:
        session.close()

    from src.scheduler.runner import start_scheduler
    start_scheduler()


@cli.command()
def initdb():
    """Initialize the database (create tables)."""
    init_db()
    click.echo("Database initialized.")


def main():
    cli()


if __name__ == "__main__":
    main()

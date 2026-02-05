"""Main crawl-extract-persist pipeline for a single school."""

import json
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.config import settings
from src.crawler.client import CrawlerClient
from src.crawler.page_fetcher import FetchedPage, PageFetcher
from src.db.crud import (
    create_review_flag,
    get_field_source,
    get_or_create_requirement,
    mark_requirement_verified,
    set_needs_review,
    update_requirement_field,
    upsert_field_source,
)
from src.db.models import School
from src.extraction.extractor import ExtractionResult, FieldExtraction, RequirementsExtractor
from src.extraction.patterns import ALL_FIELD_KEYS

logger = logging.getLogger("canmed.pipeline")


async def process_school(
    school: School,
    session: Session,
    client: CrawlerClient,
    cycle_label: str | None = None,
) -> dict:
    """Crawl, extract, and persist requirements for one school.

    Returns a summary dict with stats.
    """
    cycle = cycle_label or settings.active_cycle_label
    school_log = f"[{school.name}]"
    logger.info("%s Starting crawl from %s", school_log, school.admissions_url)

    # 1. Crawl
    fetcher = PageFetcher(
        domain=school.domain,
        start_url=school.admissions_url,
        client=client,
    )
    pages: list[FetchedPage] = await fetcher.crawl()

    if not pages:
        logger.warning("%s No pages fetched; skipping extraction.", school_log)
        return {
            "school": school.name,
            "pages_fetched": 0,
            "fields_found": 0,
            "fields_missing": len(ALL_FIELD_KEYS),
            "conflicts": 0,
            "status": "no_pages",
        }

    # 2. Extract
    extractor = RequirementsExtractor()
    extraction: ExtractionResult = extractor.extract(pages, school.admissions_url)

    logger.info(
        "%s Extraction: %d found, %d missing, cycle=%s",
        school_log,
        extraction.fields_found,
        extraction.fields_missing,
        extraction.detected_cycle,
    )

    # 3. Check cycle mismatch
    if extraction.detected_cycle and extraction.detected_cycle != cycle:
        logger.warning(
            "%s Detected cycle '%s' differs from active '%s'",
            school_log,
            extraction.detected_cycle,
            cycle,
        )
        create_review_flag(
            session,
            school_id=school.id,
            cycle_year_label=cycle,
            flag_type="cycle_mismatch",
            details={
                "expected_cycle": cycle,
                "detected_cycle": extraction.detected_cycle,
                "source_url": school.admissions_url,
            },
        )

    # 4. Persist to DB
    req = get_or_create_requirement(
        session, school.id, cycle, school.admissions_url
    )
    conflicts = 0

    for field_key in ALL_FIELD_KEYS:
        fe: FieldExtraction = extraction.fields.get(field_key)
        if fe is None:
            continue

        # Check for conflict with existing data
        existing_source = get_field_source(session, req.id, field_key)
        old_value = getattr(req, field_key, None)

        if existing_source and old_value and old_value != "Not published":
            # There is existing data—check if new data differs
            if fe.content_hash != existing_source.hash:
                if fe.source_url == existing_source.source_url:
                    # Same source URL → auto-update (wording changed on same page)
                    logger.info(
                        "%s Field '%s' updated from same source: %s",
                        school_log, field_key, fe.source_url,
                    )
                    update_requirement_field(session, req, field_key, fe.value)
                    upsert_field_source(
                        session, req.id, field_key,
                        fe.source_url, fe.page_title, fe.excerpt, fe.content_hash,
                    )
                else:
                    # Different source URL → potential conflict
                    conflicts += 1
                    logger.warning(
                        "%s CONFLICT on '%s': old=%s new=%s",
                        school_log, field_key,
                        existing_source.source_url, fe.source_url,
                    )
                    create_review_flag(
                        session,
                        school_id=school.id,
                        cycle_year_label=cycle,
                        flag_type="conflict",
                        details={
                            "field_key": field_key,
                            "old_value": old_value,
                            "old_source_url": existing_source.source_url,
                            "new_value": fe.value,
                            "new_source_url": fe.source_url,
                            "old_excerpt": existing_source.excerpt_text,
                            "new_excerpt": fe.excerpt,
                        },
                    )
                    set_needs_review(
                        session, req,
                        f"Conflict detected for field '{field_key}' from different sources.",
                    )
            # else: hash matches, no change needed
        else:
            # No existing data or was "Not published" → just set it
            update_requirement_field(session, req, field_key, fe.value)
            upsert_field_source(
                session, req.id, field_key,
                fe.source_url, fe.page_title, fe.excerpt, fe.content_hash,
            )

    # Flag unknown Yes/No fields for review
    for ynf in ["mcat_required", "prereqs_required", "casper_required"]:
        if getattr(req, ynf) == "Unknown":
            set_needs_review(
                session, req,
                f"Field '{ynf}' could not be determined; set to 'Unknown'.",
            )

    # 5. Update verification timestamp
    mark_requirement_verified(session, req)
    session.commit()

    summary = {
        "school": school.name,
        "pages_fetched": extraction.pages_searched,
        "fields_found": extraction.fields_found,
        "fields_missing": extraction.fields_missing,
        "conflicts": conflicts,
        "detected_cycle": extraction.detected_cycle,
        "status": "ok" if conflicts == 0 else "conflicts_flagged",
    }
    logger.info("%s Pipeline complete: %s", school_log, json.dumps(summary))
    return summary

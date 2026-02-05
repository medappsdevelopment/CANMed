"""CRUD helpers for the database layer."""

import json
from datetime import datetime, timezone

from sqlalchemy import and_
from sqlalchemy.orm import Session

from src.db.models import RequirementFieldSource, Requirements, ReviewFlag, School


# ── Schools ──────────────────────────────────────────────────────────────────

def get_all_schools(session: Session) -> list[School]:
    return session.query(School).order_by(School.name).all()


def get_school_by_id(session: Session, school_id: int) -> School | None:
    return session.get(School, school_id)


# ── Requirements ─────────────────────────────────────────────────────────────

def get_or_create_requirement(
    session: Session, school_id: int, cycle_year_label: str, overall_source_url: str
) -> Requirements:
    req = (
        session.query(Requirements)
        .filter(
            and_(
                Requirements.school_id == school_id,
                Requirements.cycle_year_label == cycle_year_label,
            )
        )
        .first()
    )
    if req is None:
        req = Requirements(
            school_id=school_id,
            cycle_year_label=cycle_year_label,
            overall_source_url=overall_source_url,
        )
        session.add(req)
        session.flush()
    return req


def update_requirement_field(
    session: Session,
    req: Requirements,
    field_key: str,
    new_value: str,
) -> None:
    """Update a single field on the Requirements row."""
    setattr(req, field_key, new_value)


def mark_requirement_verified(session: Session, req: Requirements) -> None:
    req.last_verified_date = datetime.now(timezone.utc)


def set_needs_review(session: Session, req: Requirements, notes: str) -> None:
    req.validation_status = "Needs Review"
    req.needs_review = True
    req.review_notes = notes


# ── Field Sources ────────────────────────────────────────────────────────────

def upsert_field_source(
    session: Session,
    requirements_id: int,
    field_key: str,
    source_url: str,
    page_title: str,
    excerpt_text: str,
    content_hash: str,
) -> RequirementFieldSource:
    existing = (
        session.query(RequirementFieldSource)
        .filter(
            and_(
                RequirementFieldSource.requirements_id == requirements_id,
                RequirementFieldSource.field_key == field_key,
            )
        )
        .first()
    )
    now = datetime.now(timezone.utc)
    if existing:
        existing.source_url = source_url
        existing.page_title = page_title
        existing.excerpt_text = excerpt_text
        existing.retrieved_at = now
        existing.hash = content_hash
        return existing

    fs = RequirementFieldSource(
        requirements_id=requirements_id,
        field_key=field_key,
        source_url=source_url,
        page_title=page_title,
        excerpt_text=excerpt_text,
        retrieved_at=now,
        hash=content_hash,
    )
    session.add(fs)
    session.flush()
    return fs


def get_field_source(
    session: Session, requirements_id: int, field_key: str
) -> RequirementFieldSource | None:
    return (
        session.query(RequirementFieldSource)
        .filter(
            and_(
                RequirementFieldSource.requirements_id == requirements_id,
                RequirementFieldSource.field_key == field_key,
            )
        )
        .first()
    )


# ── Review Flags ─────────────────────────────────────────────────────────────

def create_review_flag(
    session: Session,
    school_id: int,
    cycle_year_label: str,
    flag_type: str,
    details: dict,
) -> ReviewFlag:
    flag = ReviewFlag(
        school_id=school_id,
        cycle_year_label=cycle_year_label,
        flag_type=flag_type,
        details_json=json.dumps(details, ensure_ascii=False),
    )
    session.add(flag)
    session.flush()
    return flag


def get_open_flags(session: Session, school_id: int | None = None) -> list[ReviewFlag]:
    q = session.query(ReviewFlag).filter(ReviewFlag.status == "open")
    if school_id is not None:
        q = q.filter(ReviewFlag.school_id == school_id)
    return q.order_by(ReviewFlag.created_at.desc()).all()

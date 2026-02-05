"""FastAPI admin endpoints for review queue and status."""

import asyncio
import json

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from src.db.crud import (
    get_all_schools,
    get_open_flags,
    get_or_create_requirement,
    get_school_by_id,
)
from src.db.engine import get_session, init_db
from src.db.models import Requirements, ReviewFlag

app = FastAPI(title="Canada Premed Hub – Admin API", version="0.1.0")


def _get_db():
    session = get_session()
    try:
        yield session
    finally:
        session.close()


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/api/schools")
def list_schools(db: Session = Depends(_get_db)):
    schools = get_all_schools(db)
    return [
        {
            "id": s.id,
            "name": s.name,
            "province": s.province,
            "admissions_url": s.admissions_url,
        }
        for s in schools
    ]


@app.get("/api/schools/{school_id}/requirements")
def get_requirements(school_id: int, db: Session = Depends(_get_db)):
    school = get_school_by_id(db, school_id)
    if not school:
        raise HTTPException(status_code=404, detail="School not found")
    reqs = school.requirements
    return [
        {
            "id": r.id,
            "cycle_year_label": r.cycle_year_label,
            "gpa_min_text": r.gpa_min_text,
            "gpa_calc_text": r.gpa_calc_text,
            "mcat_required": r.mcat_required,
            "mcat_min_text": r.mcat_min_text,
            "prereqs_required": r.prereqs_required,
            "prereqs_text": r.prereqs_text,
            "casper_required": r.casper_required,
            "casper_notes": r.casper_notes,
            "references_text": r.references_text,
            "essays_text": r.essays_text,
            "other_text": r.other_text,
            "overall_source_url": r.overall_source_url,
            "last_verified_date": r.last_verified_date.isoformat() if r.last_verified_date else None,
            "validation_status": r.validation_status,
            "needs_review": r.needs_review,
            "review_notes": r.review_notes,
            "field_sources": [
                {
                    "field_key": fs.field_key,
                    "source_url": fs.source_url,
                    "page_title": fs.page_title,
                    "excerpt_text": fs.excerpt_text,
                    "retrieved_at": fs.retrieved_at.isoformat() if fs.retrieved_at else None,
                }
                for fs in r.field_sources
            ],
        }
        for r in reqs
    ]


@app.get("/api/review-flags")
def list_review_flags(school_id: int | None = None, db: Session = Depends(_get_db)):
    flags = get_open_flags(db, school_id)
    return [
        {
            "id": f.id,
            "school_id": f.school_id,
            "cycle_year_label": f.cycle_year_label,
            "flag_type": f.flag_type,
            "details": json.loads(f.details_json),
            "created_at": f.created_at.isoformat() if f.created_at else None,
            "status": f.status,
        }
        for f in flags
    ]


@app.post("/api/review-flags/{flag_id}/resolve")
def resolve_flag(flag_id: int, db: Session = Depends(_get_db)):
    flag = db.get(ReviewFlag, flag_id)
    if not flag:
        raise HTTPException(status_code=404, detail="Flag not found")
    flag.status = "resolved"
    db.commit()
    return {"status": "resolved"}


@app.post("/api/review-flags/{flag_id}/dismiss")
def dismiss_flag(flag_id: int, db: Session = Depends(_get_db)):
    flag = db.get(ReviewFlag, flag_id)
    if not flag:
        raise HTTPException(status_code=404, detail="Flag not found")
    flag.status = "dismissed"
    db.commit()
    return {"status": "dismissed"}


@app.post("/api/crawl/{school_id}")
async def trigger_crawl(school_id: int, db: Session = Depends(_get_db)):
    """Trigger a manual crawl for one school."""
    school = get_school_by_id(db, school_id)
    if not school:
        raise HTTPException(status_code=404, detail="School not found")
    db.close()

    from src.scheduler.jobs import crawl_single_school
    result = await crawl_single_school(school_id)
    return result

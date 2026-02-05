"""Integration test: full pipeline with a mocked HTTP school site."""

import os
import pytest
import httpx
import respx

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.crawler.client import CrawlerClient
from src.db.models import Base, School, Requirements, RequirementFieldSource, ReviewFlag
from src.pipeline import process_school

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "fixtures")


def _load_fixture(name: str) -> str:
    with open(os.path.join(FIXTURES_DIR, name), "r", encoding="utf-8") as f:
        return f.read()


@pytest.fixture
def db_session():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def mock_school(db_session: Session) -> School:
    school = School(
        name="Test University",
        province="ON",
        website_url="https://test.example.ca/",
        admissions_url="https://test.example.ca/admissions",
        domain="test.example.ca",
    )
    db_session.add(school)
    db_session.commit()
    db_session.refresh(school)
    return school


@pytest.fixture
def mock_html():
    return _load_fixture("sample_admissions.html")


@pytest.mark.asyncio
async def test_full_pipeline(db_session, mock_school, mock_html):
    """Test the complete crawl-extract-persist pipeline with mocked HTTP."""
    with respx.mock(assert_all_called=False) as mock:
        # Mock the robots.txt
        mock.get("https://test.example.ca/robots.txt").mock(
            return_value=httpx.Response(200, text="User-agent: *\nAllow: /")
        )
        # Mock the main admissions page
        mock.get("https://test.example.ca/admissions").mock(
            return_value=httpx.Response(
                200,
                text=mock_html,
                headers={"content-type": "text/html; charset=utf-8"},
            )
        )
        # Mock a linked requirements page (same content for simplicity)
        mock.get("https://test.example.ca/admissions/requirements").mock(
            return_value=httpx.Response(
                200,
                text=mock_html,
                headers={"content-type": "text/html; charset=utf-8"},
            )
        )

        async with CrawlerClient() as client:
            result = await process_school(
                mock_school, db_session, client, cycle_label="2026\u20132027"
            )

    # Check pipeline result
    assert result["school"] == "Test University"
    assert result["pages_fetched"] >= 1
    assert result["fields_found"] > 0

    # Check database
    reqs = db_session.query(Requirements).filter_by(school_id=mock_school.id).all()
    assert len(reqs) == 1
    req = reqs[0]
    assert req.cycle_year_label == "2026\u20132027"
    assert req.overall_source_url == "https://test.example.ca/admissions"
    assert req.last_verified_date is not None

    # GPA extracted
    assert req.gpa_min_text != "Not published"
    assert "3.5" in req.gpa_min_text

    # MCAT required
    assert req.mcat_required == "Yes"

    # Field sources created
    sources = (
        db_session.query(RequirementFieldSource)
        .filter_by(requirements_id=req.id)
        .all()
    )
    assert len(sources) > 0
    for s in sources:
        assert s.source_url.startswith("https://")
        assert s.hash != ""


@pytest.mark.asyncio
async def test_pipeline_no_pages(db_session, mock_school):
    """Test pipeline behavior when no pages can be fetched."""
    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://test.example.ca/robots.txt").mock(
            return_value=httpx.Response(404)
        )
        mock.get("https://test.example.ca/admissions").mock(
            return_value=httpx.Response(500)
        )

        async with CrawlerClient() as client:
            result = await process_school(
                mock_school, db_session, client, cycle_label="2026\u20132027"
            )

    assert result["status"] == "no_pages"
    assert result["pages_fetched"] == 0


@pytest.mark.asyncio
async def test_pipeline_conflict_detection(db_session, mock_school, mock_html):
    """Test that running the pipeline twice with changed content creates a review flag."""
    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://test.example.ca/robots.txt").mock(
            return_value=httpx.Response(200, text="User-agent: *\nAllow: /")
        )
        mock.get("https://test.example.ca/admissions").mock(
            return_value=httpx.Response(
                200,
                text=mock_html,
                headers={"content-type": "text/html; charset=utf-8"},
            )
        )
        mock.get("https://test.example.ca/admissions/requirements").mock(
            return_value=httpx.Response(
                200,
                text=mock_html,
                headers={"content-type": "text/html; charset=utf-8"},
            )
        )

        async with CrawlerClient() as client:
            await process_school(
                mock_school, db_session, client, cycle_label="2026\u20132027"
            )

    # Now change the GPA field source URL to simulate a different source
    req = db_session.query(Requirements).filter_by(school_id=mock_school.id).first()
    gpa_source = (
        db_session.query(RequirementFieldSource)
        .filter_by(requirements_id=req.id, field_key="gpa_min_text")
        .first()
    )
    if gpa_source:
        gpa_source.source_url = "https://test.example.ca/old-page"
        gpa_source.hash = "different_hash_value"
        db_session.commit()

    # Run pipeline again – should detect conflict
    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://test.example.ca/robots.txt").mock(
            return_value=httpx.Response(200, text="User-agent: *\nAllow: /")
        )
        mock.get("https://test.example.ca/admissions").mock(
            return_value=httpx.Response(
                200,
                text=mock_html,
                headers={"content-type": "text/html; charset=utf-8"},
            )
        )
        mock.get("https://test.example.ca/admissions/requirements").mock(
            return_value=httpx.Response(
                200,
                text=mock_html,
                headers={"content-type": "text/html; charset=utf-8"},
            )
        )

        async with CrawlerClient() as client:
            # Refresh the school object in the current session
            db_session.refresh(mock_school)
            result = await process_school(
                mock_school, db_session, client, cycle_label="2026\u20132027"
            )

    # Should have flagged conflicts
    flags = db_session.query(ReviewFlag).filter_by(school_id=mock_school.id).all()
    assert len(flags) >= 1
    conflict_flags = [f for f in flags if f.flag_type == "conflict"]
    assert len(conflict_flags) >= 1

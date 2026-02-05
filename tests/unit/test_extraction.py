"""Unit tests for the extraction module using saved HTML fixtures."""

import os
import pytest

from src.crawler.html_cleaner import extract_clean_text, extract_title, extract_links
from src.crawler.page_fetcher import FetchedPage
from src.extraction.extractor import RequirementsExtractor
from src.extraction.patterns import (
    FIELD_CASPER_NOTES,
    FIELD_CASPER_REQUIRED,
    FIELD_ESSAYS,
    FIELD_GPA_CALC,
    FIELD_GPA_MIN,
    FIELD_MCAT_MIN,
    FIELD_MCAT_REQUIRED,
    FIELD_OTHER,
    FIELD_PREREQS_REQUIRED,
    FIELD_PREREQS_TEXT,
    FIELD_REFERENCES,
)

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "fixtures")


def _load_fixture(name: str) -> str:
    with open(os.path.join(FIXTURES_DIR, name), "r", encoding="utf-8") as f:
        return f.read()


def _make_page(html: str, url: str = "https://example.ca/admissions") -> FetchedPage:
    return FetchedPage(
        url=url,
        title=extract_title(html),
        clean_text=extract_clean_text(html),
        raw_html=html,
        depth=0,
        link_score=1.0,
    )


class TestHTMLCleaner:
    def test_extract_title(self):
        html = _load_fixture("sample_admissions.html")
        title = extract_title(html)
        assert "MD Program Admissions" in title

    def test_clean_text_removes_nav(self):
        html = _load_fixture("sample_admissions.html")
        text = extract_clean_text(html)
        # Nav content should be stripped
        assert "Privacy Policy" not in text
        # Main content should remain
        assert "minimum GPA" in text

    def test_extract_links(self):
        html = _load_fixture("sample_admissions.html")
        links = extract_links(html, "https://example.ca/admissions")
        urls = [url for url, _ in links]
        assert any("/admissions/requirements" in u for u in urls)


class TestFullExtraction:
    """Test extraction from the sample_admissions.html fixture."""

    @pytest.fixture
    def result(self):
        html = _load_fixture("sample_admissions.html")
        page = _make_page(html)
        extractor = RequirementsExtractor()
        return extractor.extract([page], "https://example.ca/admissions")

    def test_gpa_min(self, result):
        field = result.fields[FIELD_GPA_MIN]
        assert field.value != "Not published"
        assert "3.50" in field.value or "3.5" in field.value

    def test_gpa_calc(self, result):
        field = result.fields[FIELD_GPA_CALC]
        assert field.value != "Not published"
        assert "calculated" in field.value.lower() or "wGPA" in field.value

    def test_mcat_required_yes(self, result):
        field = result.fields[FIELD_MCAT_REQUIRED]
        assert field.value == "Yes"

    def test_mcat_min(self, result):
        field = result.fields[FIELD_MCAT_MIN]
        assert field.value != "Not published"
        assert "125" in field.value or "500" in field.value

    def test_prereqs_required_yes(self, result):
        field = result.fields[FIELD_PREREQS_REQUIRED]
        assert field.value == "Yes"

    def test_prereqs_text(self, result):
        field = result.fields[FIELD_PREREQS_TEXT]
        assert field.value != "Not published"
        assert "prerequisite" in field.value.lower() or "Biology" in field.value

    def test_casper_required_yes(self, result):
        field = result.fields[FIELD_CASPER_REQUIRED]
        assert field.value == "Yes"

    def test_casper_notes(self, result):
        field = result.fields[FIELD_CASPER_NOTES]
        assert field.value != "Not published"
        assert "Snapshot" in field.value or "CASPer" in field.value

    def test_references(self, result):
        field = result.fields[FIELD_REFERENCES]
        assert field.value != "Not published"
        assert "3" in field.value or "CAF" in field.value or "OMSAS" in field.value

    def test_essays(self, result):
        field = result.fields[FIELD_ESSAYS]
        assert field.value != "Not published"
        assert "essay" in field.value.lower() or "250" in field.value

    def test_other(self, result):
        field = result.fields[FIELD_OTHER]
        assert field.value != "Not published"
        assert "Canadian citizen" in field.value or "permanent resident" in field.value

    def test_cycle_detection(self, result):
        assert result.detected_cycle is not None
        assert "2026" in result.detected_cycle and "2027" in result.detected_cycle

    def test_all_fields_have_source_url(self, result):
        for key, field in result.fields.items():
            assert field.source_url, f"Field {key} missing source_url"

    def test_all_fields_have_hash(self, result):
        for key, field in result.fields.items():
            assert field.content_hash, f"Field {key} missing hash"

    def test_stats(self, result):
        assert result.pages_searched == 1
        assert result.fields_found > 0


class TestMCATNotRequired:
    """Test extraction when MCAT is explicitly NOT required."""

    def test_mcat_not_required(self):
        html = _load_fixture("sample_mcat_page.html")
        page = _make_page(html)
        extractor = RequirementsExtractor()
        result = extractor.extract([page], "https://example.ca/admissions")
        assert result.fields[FIELD_MCAT_REQUIRED].value == "No"

    def test_casper_required_on_alt_page(self):
        html = _load_fixture("sample_mcat_page.html")
        page = _make_page(html)
        extractor = RequirementsExtractor()
        result = extractor.extract([page], "https://example.ca/admissions")
        assert result.fields[FIELD_CASPER_REQUIRED].value == "Yes"


class TestNoInfo:
    """Test extraction when page has no admissions info."""

    def test_all_fields_not_published(self):
        html = _load_fixture("sample_no_info.html")
        page = _make_page(html)
        extractor = RequirementsExtractor()
        result = extractor.extract([page], "https://example.ca/admissions")
        assert result.fields[FIELD_GPA_MIN].value == "Not published"
        assert result.fields[FIELD_MCAT_MIN].value == "Not published"
        assert result.fields[FIELD_PREREQS_TEXT].value == "Not published"
        assert result.fields[FIELD_CASPER_NOTES].value == "Not published"
        assert result.fields[FIELD_REFERENCES].value == "Not published"
        assert result.fields[FIELD_ESSAYS].value == "Not published"
        assert result.fields[FIELD_OTHER].value == "Not published"

    def test_yes_no_fields_unknown(self):
        html = _load_fixture("sample_no_info.html")
        page = _make_page(html)
        extractor = RequirementsExtractor()
        result = extractor.extract([page], "https://example.ca/admissions")
        assert result.fields[FIELD_MCAT_REQUIRED].value == "Unknown"
        assert result.fields[FIELD_PREREQS_REQUIRED].value == "Unknown"
        assert result.fields[FIELD_CASPER_REQUIRED].value == "Unknown"


class TestMultiPageExtraction:
    """Test that extraction picks the best data from multiple pages."""

    def test_combines_pages(self):
        """First page has MCAT not required, second page has full info."""
        html_mcat = _load_fixture("sample_mcat_page.html")
        html_full = _load_fixture("sample_admissions.html")
        page1 = _make_page(html_mcat, "https://example.ca/mcat")
        page1.link_score = 0.8
        page2 = _make_page(html_full, "https://example.ca/admissions")
        page2.link_score = 1.0
        extractor = RequirementsExtractor()
        result = extractor.extract([page1, page2], "https://example.ca/admissions")
        # GPA comes from full page
        assert result.fields[FIELD_GPA_MIN].value != "Not published"
        assert result.pages_searched == 2

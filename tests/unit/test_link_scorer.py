"""Unit tests for link scoring."""

from src.crawler.link_scorer import score_link


class TestLinkScorer:
    def test_admissions_keyword_boosts(self):
        score = score_link("https://example.ca/admissions/requirements", "Requirements")
        assert score > 0.0

    def test_multiple_keywords_stack(self):
        s1 = score_link("https://example.ca/admissions", "Admissions")
        s2 = score_link("https://example.ca/admissions/requirements", "Requirements & Eligibility")
        assert s2 > s1

    def test_negative_keywords_reduce(self):
        s1 = score_link("https://example.ca/admissions", "Admissions")
        s2 = score_link("https://example.ca/news/admissions", "Latest Admissions News")
        assert s2 < s1

    def test_pdf_penalized(self):
        score = score_link("https://example.ca/admissions/brochure.pdf", "Admissions Brochure")
        assert score < score_link("https://example.ca/admissions", "Admissions")

    def test_unrelated_link_zero(self):
        score = score_link("https://example.ca/about/history", "Our History")
        assert score == 0.0

    def test_score_clamped(self):
        # Even many keywords shouldn't exceed 1.0
        score = score_link(
            "https://example.ca/admissions/requirements/eligibility/mcat/gpa/casper",
            "Admissions Requirements Eligibility MCAT GPA CASPer Prerequisites",
        )
        assert score <= 1.0

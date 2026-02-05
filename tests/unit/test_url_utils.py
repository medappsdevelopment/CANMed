"""Unit tests for URL utilities."""

from src.crawler.url_utils import canonicalize_url, is_same_domain, resolve_url


class TestCanonicalizeURL:
    def test_strips_fragment(self):
        assert canonicalize_url("https://example.ca/page#section") == "https://example.ca/page"

    def test_normalizes_trailing_slash(self):
        assert canonicalize_url("https://example.ca/page/") == "https://example.ca/page"

    def test_lowercases_host(self):
        assert canonicalize_url("https://EXAMPLE.CA/Page") == "https://example.ca/Page"

    def test_forces_https(self):
        result = canonicalize_url("http://example.ca/page")
        assert result.startswith("https://")

    def test_preserves_query(self):
        result = canonicalize_url("https://example.ca/page?a=1")
        assert "a=1" in result


class TestIsSameDomain:
    def test_exact_match(self):
        assert is_same_domain("https://ubc.ca/page", "ubc.ca")

    def test_subdomain_match(self):
        assert is_same_domain("https://mdprogram.med.ubc.ca/admissions", "ubc.ca")

    def test_different_domain(self):
        assert not is_same_domain("https://google.com/search", "ubc.ca")


class TestResolveURL:
    def test_relative(self):
        result = resolve_url("https://example.ca/admissions/", "requirements")
        assert result == "https://example.ca/admissions/requirements"

    def test_absolute(self):
        result = resolve_url("https://example.ca/", "https://example.ca/admissions")
        assert result == "https://example.ca/admissions"

    def test_mailto_returns_none(self):
        assert resolve_url("https://example.ca/", "mailto:info@example.ca") is None

    def test_javascript_returns_none(self):
        assert resolve_url("https://example.ca/", "javascript:void(0)") is None

    def test_hash_only_returns_none(self):
        assert resolve_url("https://example.ca/", "#top") is None

    def test_http_upgraded_to_https(self):
        result = resolve_url("https://example.ca/", "http://example.ca/page")
        assert result.startswith("https://")

"""URL canonicalization and domain helpers."""

from urllib.parse import urljoin, urlparse, urlunparse


def canonicalize_url(url: str) -> str:
    """Normalize a URL: strip fragment, normalize trailing slash, lowercase scheme+host."""
    parsed = urlparse(url)
    # Must be https
    scheme = "https"
    netloc = parsed.netloc.lower()
    path = parsed.path.rstrip("/") or "/"
    # Rebuild without fragment, with cleaned query
    return urlunparse((scheme, netloc, path, parsed.params, parsed.query, ""))


def is_same_domain(url: str, domain: str) -> bool:
    """Check if a URL belongs to the given institutional domain.

    Matches both exact domain and subdomains. E.g. domain='ubc.ca' matches
    'mdprogram.med.ubc.ca'.
    """
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    domain = domain.lower()
    return host == domain or host.endswith("." + domain)


def resolve_url(base_url: str, href: str) -> str | None:
    """Resolve a relative URL against a base, returning an absolute HTTPS URL or None."""
    if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
        return None
    absolute = urljoin(base_url, href)
    parsed = urlparse(absolute)
    if parsed.scheme not in ("http", "https"):
        return None
    # Force HTTPS
    if parsed.scheme == "http":
        absolute = "https" + absolute[4:]
    return canonicalize_url(absolute)


def get_domain_from_url(url: str) -> str:
    return urlparse(url).netloc.lower()

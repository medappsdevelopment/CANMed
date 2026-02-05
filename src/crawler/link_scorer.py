"""Score internal links by relevance to admissions requirements."""

import re
from urllib.parse import urlparse

# Keywords that boost a link's relevance score
ADMISSIONS_KEYWORDS = [
    "requirements",
    "admissions",
    "admission",
    "apply",
    "eligibility",
    "mcat",
    "gpa",
    "casper",
    "prerequisites",
    "prerequisite",
    "references",
    "essays",
    "faq",
    "selection",
    "criteria",
    "md-program",
    "md program",
    "undergraduate-medical",
    "undergraduate medical",
    "how to apply",
    "how-to-apply",
    "application",
]

# Negative keywords: paths unlikely to contain admissions info
NEGATIVE_KEYWORDS = [
    "news",
    "events",
    "calendar",
    "faculty",
    "staff",
    "directory",
    "alumni",
    "donate",
    "giving",
    "contact",
    "careers",
    "jobs",
    "research",
    "publications",
    "library",
    "login",
    "portal",
    "intranet",
    "privacy",
    "accessibility",
    "copyright",
    "sitemap",
]


def score_link(url: str, anchor_text: str = "") -> float:
    """Return a relevance score (0.0–1.0) for a link based on URL path and anchor text."""
    path = urlparse(url).path.lower()
    text = anchor_text.lower()
    combined = path + " " + text

    score = 0.0

    for kw in ADMISSIONS_KEYWORDS:
        if kw in combined:
            score += 0.15

    for neg in NEGATIVE_KEYWORDS:
        if neg in path:
            score -= 0.1

    # Penalize file downloads
    if re.search(r"\.(pdf|docx?|xlsx?|pptx?|zip)$", path, re.IGNORECASE):
        score -= 0.3

    return max(0.0, min(1.0, score))

"""Field-by-field extraction engine using pattern matching on crawled pages."""

import hashlib
import logging
import re
from dataclasses import dataclass, field

from src.crawler.page_fetcher import FetchedPage
from src.extraction.patterns import (
    ALL_FIELD_KEYS,
    CASPER_NOTES_PATTERNS,
    CASPER_REQUIRED_NEGATIVE,
    CASPER_REQUIRED_POSITIVE,
    CYCLE_YEAR_PATTERNS,
    ESSAYS_PATTERNS,
    EXCERPT_WINDOW,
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
    GPA_CALC_PATTERNS,
    GPA_MIN_PATTERNS,
    MCAT_MIN_PATTERNS,
    MCAT_REQUIRED_NEGATIVE,
    MCAT_REQUIRED_POSITIVE,
    OTHER_PATTERNS,
    PREREQS_REQUIRED_NEGATIVE,
    PREREQS_REQUIRED_POSITIVE,
    PREREQS_TEXT_PATTERNS,
    REFERENCES_PATTERNS,
)

logger = logging.getLogger("canmed.extraction")


@dataclass
class FieldExtraction:
    """Result of extracting a single field from pages."""

    field_key: str
    value: str
    source_url: str
    page_title: str
    excerpt: str  # surrounding context
    content_hash: str


@dataclass
class ExtractionResult:
    """Aggregated extraction results for one school."""

    fields: dict[str, FieldExtraction] = field(default_factory=dict)
    detected_cycle: str | None = None
    pages_searched: int = 0
    fields_found: int = 0
    fields_missing: int = 0


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _get_excerpt(text: str, match: re.Match, window: int = EXCERPT_WINDOW) -> str:
    """Extract surrounding context around a regex match."""
    start = max(0, match.start() - window)
    end = min(len(text), match.end() + window)
    excerpt = text[start:end].strip()
    if start > 0:
        excerpt = "..." + excerpt
    if end < len(text):
        excerpt = excerpt + "..."
    return excerpt


def _search_patterns(
    text: str,
    patterns: list[re.Pattern],
    use_group: int = 0,
) -> tuple[re.Match | None, str]:
    """Try patterns in order; return (match, extracted_text) or (None, '')."""
    for pat in patterns:
        m = pat.search(text)
        if m:
            try:
                val = m.group(use_group)
            except IndexError:
                val = m.group(0)
            return m, val.strip()
    return None, ""


def _determine_yes_no(
    text: str,
    positive_patterns: list[re.Pattern],
    negative_patterns: list[re.Pattern],
) -> str:
    """Return 'Yes', 'No', or 'Unknown'.

    When both positive and negative patterns match, check whether the negative
    match fully contains (overlaps) the positive match. If so, the negative
    context wins (return 'No'). If there are genuinely independent matches for
    both, return 'Unknown'.
    """
    pos_matches = []
    for p in positive_patterns:
        m = p.search(text)
        if m:
            pos_matches.append(m)
    neg_matches = []
    for p in negative_patterns:
        m = p.search(text)
        if m:
            neg_matches.append(m)

    has_pos = len(pos_matches) > 0
    has_neg = len(neg_matches) > 0

    if has_pos and not has_neg:
        return "Yes"
    if has_neg and not has_pos:
        return "No"
    if has_pos and has_neg:
        # Check if every positive match is subsumed by a negative match
        all_subsumed = True
        for pm in pos_matches:
            subsumed = False
            for nm in neg_matches:
                if nm.start() <= pm.start() and nm.end() >= pm.end():
                    subsumed = True
                    break
            if not subsumed:
                all_subsumed = False
                break
        if all_subsumed:
            return "No"
        # Check the reverse: all negative matches subsumed by positive
        all_neg_subsumed = True
        for nm in neg_matches:
            subsumed = False
            for pm in pos_matches:
                if pm.start() <= nm.start() and pm.end() >= nm.end():
                    subsumed = True
                    break
            if not subsumed:
                all_neg_subsumed = False
                break
        if all_neg_subsumed:
            return "Yes"
        return "Unknown"
    return ""  # no mention at all


class RequirementsExtractor:
    """Extract all requirement fields from a list of crawled pages."""

    def extract(self, pages: list[FetchedPage], overall_source_url: str) -> ExtractionResult:
        result = ExtractionResult(pages_searched=len(pages))

        # Detect cycle year from any page
        result.detected_cycle = self._detect_cycle(pages)

        # For each field, search pages in order of relevance (link_score desc)
        sorted_pages = sorted(pages, key=lambda p: p.link_score, reverse=True)

        # GPA
        self._extract_field(
            result, sorted_pages, FIELD_GPA_MIN, GPA_MIN_PATTERNS,
            overall_source_url, use_group=0,
        )
        self._extract_field(
            result, sorted_pages, FIELD_GPA_CALC, GPA_CALC_PATTERNS,
            overall_source_url, use_group=0,
        )

        # MCAT
        self._extract_yes_no_field(
            result, sorted_pages, FIELD_MCAT_REQUIRED,
            MCAT_REQUIRED_POSITIVE, MCAT_REQUIRED_NEGATIVE,
            overall_source_url,
        )
        self._extract_field(
            result, sorted_pages, FIELD_MCAT_MIN, MCAT_MIN_PATTERNS,
            overall_source_url, use_group=0,
        )

        # Prerequisites
        self._extract_yes_no_field(
            result, sorted_pages, FIELD_PREREQS_REQUIRED,
            PREREQS_REQUIRED_POSITIVE, PREREQS_REQUIRED_NEGATIVE,
            overall_source_url,
        )
        self._extract_field(
            result, sorted_pages, FIELD_PREREQS_TEXT, PREREQS_TEXT_PATTERNS,
            overall_source_url, use_group=0,
        )

        # CASPer
        self._extract_yes_no_field(
            result, sorted_pages, FIELD_CASPER_REQUIRED,
            CASPER_REQUIRED_POSITIVE, CASPER_REQUIRED_NEGATIVE,
            overall_source_url,
        )
        self._extract_field(
            result, sorted_pages, FIELD_CASPER_NOTES, CASPER_NOTES_PATTERNS,
            overall_source_url, use_group=0,
        )

        # References
        self._extract_field(
            result, sorted_pages, FIELD_REFERENCES, REFERENCES_PATTERNS,
            overall_source_url, use_group=0,
        )

        # Essays
        self._extract_field(
            result, sorted_pages, FIELD_ESSAYS, ESSAYS_PATTERNS,
            overall_source_url, use_group=0,
        )

        # Other
        self._extract_multi_pattern_field(
            result, sorted_pages, FIELD_OTHER, OTHER_PATTERNS,
            overall_source_url,
        )

        result.fields_found = sum(
            1 for f in result.fields.values() if f.value != "Not published"
        )
        result.fields_missing = len(ALL_FIELD_KEYS) - result.fields_found

        return result

    def _extract_field(
        self,
        result: ExtractionResult,
        pages: list[FetchedPage],
        field_key: str,
        patterns: list[re.Pattern],
        fallback_url: str,
        use_group: int = 0,
    ) -> None:
        for page in pages:
            m, val = _search_patterns(page.clean_text, patterns, use_group)
            if m and val:
                result.fields[field_key] = FieldExtraction(
                    field_key=field_key,
                    value=val,
                    source_url=page.url,
                    page_title=page.title,
                    excerpt=_get_excerpt(page.clean_text, m),
                    content_hash=_hash(val),
                )
                return

        # Not found on any page
        result.fields[field_key] = FieldExtraction(
            field_key=field_key,
            value="Not published",
            source_url=fallback_url,
            page_title="",
            excerpt="",
            content_hash=_hash("Not published"),
        )

    def _extract_yes_no_field(
        self,
        result: ExtractionResult,
        pages: list[FetchedPage],
        field_key: str,
        positive: list[re.Pattern],
        negative: list[re.Pattern],
        fallback_url: str,
    ) -> None:
        for page in pages:
            determination = _determine_yes_no(page.clean_text, positive, negative)
            if determination:
                # Find the actual match for excerpt
                match_obj = None
                for pat in positive + negative:
                    match_obj = pat.search(page.clean_text)
                    if match_obj:
                        break
                excerpt = _get_excerpt(page.clean_text, match_obj) if match_obj else ""
                result.fields[field_key] = FieldExtraction(
                    field_key=field_key,
                    value=determination,
                    source_url=page.url,
                    page_title=page.title,
                    excerpt=excerpt,
                    content_hash=_hash(determination),
                )
                return

        result.fields[field_key] = FieldExtraction(
            field_key=field_key,
            value="Unknown",
            source_url=fallback_url,
            page_title="",
            excerpt="",
            content_hash=_hash("Unknown"),
        )

    def _extract_multi_pattern_field(
        self,
        result: ExtractionResult,
        pages: list[FetchedPage],
        field_key: str,
        patterns: list[re.Pattern],
        fallback_url: str,
    ) -> None:
        """Extract from multiple patterns, concatenating all matches from the best page."""
        for page in pages:
            parts = []
            first_match = None
            for pat in patterns:
                for m in pat.finditer(page.clean_text):
                    if first_match is None:
                        first_match = m
                    parts.append(m.group(0).strip())
            if parts:
                combined = " ".join(dict.fromkeys(parts))  # deduplicate preserving order
                result.fields[field_key] = FieldExtraction(
                    field_key=field_key,
                    value=combined,
                    source_url=page.url,
                    page_title=page.title,
                    excerpt=_get_excerpt(page.clean_text, first_match) if first_match else "",
                    content_hash=_hash(combined),
                )
                return

        result.fields[field_key] = FieldExtraction(
            field_key=field_key,
            value="Not published",
            source_url=fallback_url,
            page_title="",
            excerpt="",
            content_hash=_hash("Not published"),
        )

    def _detect_cycle(self, pages: list[FetchedPage]) -> str | None:
        """Try to detect the admissions cycle year mentioned on the pages."""
        for page in pages:
            for pat in CYCLE_YEAR_PATTERNS:
                m = pat.search(page.clean_text)
                if m:
                    groups = m.groups()
                    if len(groups) >= 2:
                        return f"{groups[0]}\u2013{groups[1]}"
                    elif len(groups) == 1:
                        return f"Class of {groups[0]}"
        return None

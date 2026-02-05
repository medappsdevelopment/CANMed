"""Pattern-based extraction rules for each requirements field.

Each pattern set includes:
- regex patterns to locate the relevant section/sentence
- context window size for excerpt extraction
- logic for Yes/No determination where applicable
"""

import re

# ── Field keys (must match DB columns) ───────────────────────────────────────

FIELD_GPA_MIN = "gpa_min_text"
FIELD_GPA_CALC = "gpa_calc_text"
FIELD_MCAT_REQUIRED = "mcat_required"
FIELD_MCAT_MIN = "mcat_min_text"
FIELD_PREREQS_REQUIRED = "prereqs_required"
FIELD_PREREQS_TEXT = "prereqs_text"
FIELD_CASPER_REQUIRED = "casper_required"
FIELD_CASPER_NOTES = "casper_notes"
FIELD_REFERENCES = "references_text"
FIELD_ESSAYS = "essays_text"
FIELD_OTHER = "other_text"

ALL_FIELD_KEYS = [
    FIELD_GPA_MIN,
    FIELD_GPA_CALC,
    FIELD_MCAT_REQUIRED,
    FIELD_MCAT_MIN,
    FIELD_PREREQS_REQUIRED,
    FIELD_PREREQS_TEXT,
    FIELD_CASPER_REQUIRED,
    FIELD_CASPER_NOTES,
    FIELD_REFERENCES,
    FIELD_ESSAYS,
    FIELD_OTHER,
]

# Context window: characters before and after a match to include in excerpt
EXCERPT_WINDOW = 300


# ── Pattern definitions ──────────────────────────────────────────────────────

# Each entry: list of (compiled_regex, group_index_for_value_or_None)
# The extractor tries each pattern in order and uses the first match.

GPA_MIN_PATTERNS = [
    re.compile(
        r"(?:minimum|min\.?|cutoff|cut-off|threshold)\s*(?:overall\s+)?(?:cumulative\s+)?GPA\s*(?:of\s+|is\s+|:?\s*)(\d+\.?\d*)",
        re.IGNORECASE,
    ),
    re.compile(
        r"GPA\s*(?:of\s+)?(?:at\s+least\s+|minimum\s*(?:of\s+)?|must\s+be\s+(?:at\s+least\s+)?)(\d+\.?\d*)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(\d+\.?\d*)\s*(?:minimum|min)\s*(?:cumulative\s+)?GPA",
        re.IGNORECASE,
    ),
    re.compile(
        r"GPA\s*(?:requirement|required)\s*(?:is\s+|:\s*)(\d+\.?\d*)",
        re.IGNORECASE,
    ),
    # Broader: capture any sentence mentioning GPA with a number
    re.compile(
        r"(?:GPA|grade\s+point\s+average)[^.]*?(\d+\.?\d{1,2})[^.]*\.",
        re.IGNORECASE,
    ),
]

GPA_CALC_PATTERNS = [
    re.compile(
        r"((?:GPA|grade\s+point\s+average)\s+(?:is\s+)?(?:calculated|computation|weighted|converted|assessed)[^.]{0,300}\.)",
        re.IGNORECASE,
    ),
    re.compile(
        r"((?:we\s+(?:use|calculate|compute|assess)|(?:calculated|weighted|converted)\s+(?:using|based\s+on|according\s+to))[^.]*(?:GPA|grade\s+point\s+average)[^.]{0,200}\.)",
        re.IGNORECASE,
    ),
    re.compile(
        r"((?:OMSAS|AMCAS|wGPA|cGPA|aGPA)\s+(?:GPA\s+)?(?:calculation|scale|formula|conversion)[^.]{0,300}\.)",
        re.IGNORECASE,
    ),
]

MCAT_REQUIRED_POSITIVE = [
    re.compile(r"MCAT\s+(?:is\s+)?required", re.IGNORECASE),
    re.compile(r"(?:require|requires|requiring)\s+(?:the\s+)?MCAT", re.IGNORECASE),
    re.compile(r"MCAT\s+scores?\s+(?:are\s+)?required", re.IGNORECASE),
    re.compile(r"must\s+(?:have\s+)?(?:completed?|written?|taken?)\s+(?:the\s+)?MCAT", re.IGNORECASE),
    re.compile(r"applicants?\s+must\s+(?:submit|provide|write|take)\s+(?:the\s+)?MCAT", re.IGNORECASE),
]

MCAT_REQUIRED_NEGATIVE = [
    re.compile(r"MCAT\s+(?:is\s+)?not\s+required", re.IGNORECASE),
    re.compile(r"(?:do|does)\s+not\s+require\s+(?:the\s+)?MCAT", re.IGNORECASE),
    re.compile(r"MCAT\s+(?:is\s+)?not\s+(?:used|considered|needed)", re.IGNORECASE),
    re.compile(r"no\s+MCAT\s+(?:is\s+)?required", re.IGNORECASE),
    re.compile(r"without\s+(?:the\s+)?MCAT", re.IGNORECASE),
]

MCAT_MIN_PATTERNS = [
    re.compile(
        r"(?:minimum|min\.?|cutoff|cut-off|threshold)\s*MCAT[^.]{0,200}\.",
        re.IGNORECASE,
    ),
    re.compile(
        r"MCAT\s*(?:minimum|min\.?|cutoff|cut-off|threshold)[^.]{0,200}\.",
        re.IGNORECASE,
    ),
    re.compile(
        r"MCAT[^.]*(?:score|section|total)[^.]*(?:\d{2,3})[^.]{0,150}\.",
        re.IGNORECASE,
    ),
    re.compile(
        r"MCAT[^.]*(?:competitive|recommended|preferred|expected)[^.]{0,200}\.",
        re.IGNORECASE,
    ),
]

PREREQS_REQUIRED_POSITIVE = [
    re.compile(r"prerequisite(?:s)?\s+(?:are\s+)?required", re.IGNORECASE),
    re.compile(r"(?:require|requires)\s+prerequisite(?:s)?", re.IGNORECASE),
    re.compile(r"prerequisite\s+course(?:s)?", re.IGNORECASE),
    re.compile(r"required\s+(?:prerequisite\s+)?course(?:s)?", re.IGNORECASE),
    re.compile(r"must\s+(?:have\s+)?completed?\s+(?:the\s+following\s+)?(?:prerequisite|course)", re.IGNORECASE),
]

PREREQS_REQUIRED_NEGATIVE = [
    re.compile(r"no\s+prerequisite(?:s)?\s+(?:are\s+)?required", re.IGNORECASE),
    re.compile(r"prerequisite(?:s)?\s+(?:are\s+)?not\s+required", re.IGNORECASE),
    re.compile(r"(?:do|does)\s+not\s+(?:require|have)\s+(?:specific\s+)?prerequisite", re.IGNORECASE),
    re.compile(r"no\s+(?:specific\s+)?prerequisite\s+course", re.IGNORECASE),
]

PREREQS_TEXT_PATTERNS = [
    re.compile(
        r"(prerequisite(?:s)?[^.]{0,500}\.(?:\s*[A-Z][^.]{0,300}\.){0,5})",
        re.IGNORECASE,
    ),
    re.compile(
        r"(required\s+course(?:s)?[^.]{0,500}\.(?:\s*[A-Z][^.]{0,300}\.){0,3})",
        re.IGNORECASE,
    ),
]

CASPER_REQUIRED_POSITIVE = [
    re.compile(r"CASPer\s+(?:is\s+)?required", re.IGNORECASE),
    re.compile(r"(?:require|requires)\s+(?:the\s+)?CASPer", re.IGNORECASE),
    re.compile(r"must\s+(?:complete|write|take)\s+(?:the\s+)?CASPer", re.IGNORECASE),
    re.compile(r"applicants?\s+(?:are\s+)?required\s+to\s+(?:complete|write|take)\s+(?:the\s+)?CASPer", re.IGNORECASE),
    re.compile(r"CASPer\s+test\s+(?:is\s+)?required", re.IGNORECASE),
]

CASPER_REQUIRED_NEGATIVE = [
    re.compile(r"CASPer\s+(?:is\s+)?not\s+required", re.IGNORECASE),
    re.compile(r"(?:do|does)\s+not\s+require\s+(?:the\s+)?CASPer", re.IGNORECASE),
]

CASPER_NOTES_PATTERNS = [
    re.compile(
        r"(CASPer[^.]{0,400}\.(?:\s*(?:Snapshot|Duet|Situational)[^.]{0,200}\.)?)",
        re.IGNORECASE,
    ),
    re.compile(
        r"((?:Snapshot|Duet)[^.]{0,300}\.)",
        re.IGNORECASE,
    ),
]

REFERENCES_PATTERNS = [
    re.compile(
        r"((?:reference|referee|referees|letters?\s+of\s+(?:reference|recommendation)|confidential\s+assessment)[^.]{0,400}\.(?:\s*[^.]{0,200}\.){0,2})",
        re.IGNORECASE,
    ),
    re.compile(
        r"((?:OMSAS|CAF)\s*(?:confidential\s+assessment)?[^.]{0,300}\.)",
        re.IGNORECASE,
    ),
]

ESSAYS_PATTERNS = [
    re.compile(
        r"((?:essay|essays|personal\s+(?:statement|narrative)|autobiographical\s+sketch|ABS|brief\s+personal\s+essay)[^.]{0,400}\.(?:\s*[^.]{0,200}\.){0,3})",
        re.IGNORECASE,
    ),
    re.compile(
        r"((?:\d+)\s+(?:essay|short\s+answer)[^.]{0,300}\.)",
        re.IGNORECASE,
    ),
]

OTHER_PATTERNS = [
    re.compile(
        r"((?:Canadian\s+citizen|permanent\s+resident|citizenship|residency\s+requirement|IP|in-province)[^.]{0,300}\.)",
        re.IGNORECASE,
    ),
    re.compile(
        r"((?:degree\s+completion|(?:bachelor|undergraduate)\s+degree\s+(?:is\s+)?required|must\s+hold\s+a\s+degree)[^.]{0,300}\.)",
        re.IGNORECASE,
    ),
    re.compile(
        r"((?:regional|geographic|in-province)\s+(?:preference|bias|quota|stream|priority)[^.]{0,300}\.)",
        re.IGNORECASE,
    ),
    re.compile(
        r"((?:Indigenous|Black|francophone|rural)\s+(?:stream|pathway|applicant)[^.]{0,300}\.)",
        re.IGNORECASE,
    ),
]

CYCLE_YEAR_PATTERNS = [
    re.compile(r"(20\d{2})\s*[-–—]\s*(20\d{2})\s*(?:admissions?|application|entry|cycle|intake)", re.IGNORECASE),
    re.compile(r"(?:admissions?|application|entry|cycle|intake)\s*(?:for\s+)?(20\d{2})\s*[-–—]\s*(20\d{2})", re.IGNORECASE),
    re.compile(r"class\s+of\s+(20\d{2})", re.IGNORECASE),
    re.compile(r"(20\d{2})\s*[-–—]\s*(20\d{2})\s*(?:academic\s+year|entering\s+class)", re.IGNORECASE),
]

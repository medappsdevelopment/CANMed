"""Extract clean visible text from HTML, stripping nav/footer boilerplate."""

from bs4 import BeautifulSoup, Tag


# Tags that typically contain boilerplate
BOILERPLATE_TAGS = {"nav", "footer", "header", "aside", "script", "style", "noscript", "iframe"}

BOILERPLATE_ROLES = {"navigation", "banner", "contentinfo", "complementary"}

BOILERPLATE_CLASSES = {
    "nav",
    "navbar",
    "footer",
    "header",
    "sidebar",
    "menu",
    "breadcrumb",
    "breadcrumbs",
    "cookie",
    "banner",
    "social",
    "share",
    "advertisement",
    "ad-",
}


def _is_boilerplate(tag: Tag) -> bool:
    """Heuristic: is this tag likely boilerplate?"""
    if tag.name in BOILERPLATE_TAGS:
        return True
    # Guard: decomposed or malformed tags may have attrs=None
    if tag.attrs is None:
        return False
    role = tag.attrs.get("role", "")
    if isinstance(role, str) and role.lower() in BOILERPLATE_ROLES:
        return True
    classes = tag.attrs.get("class", [])
    if isinstance(classes, list):
        class_str = " ".join(classes).lower()
    else:
        class_str = str(classes).lower()
    for bp_cls in BOILERPLATE_CLASSES:
        if bp_cls in class_str:
            return True
    tag_id = tag.attrs.get("id", "")
    if isinstance(tag_id, str):
        tag_id_lower = tag_id.lower()
        for bp_cls in BOILERPLATE_CLASSES:
            if bp_cls in tag_id_lower:
                return True
    return False


def extract_clean_text(html: str) -> str:
    """Parse HTML, remove boilerplate, return visible text."""
    soup = BeautifulSoup(html, "lxml")

    # Remove boilerplate elements (collect first to avoid modifying tree during iteration)
    to_remove = [tag for tag in soup.find_all(True) if _is_boilerplate(tag)]
    for tag in to_remove:
        tag.decompose()

    text = soup.get_text(separator="\n", strip=True)
    # Collapse excessive blank lines
    lines = text.split("\n")
    cleaned = []
    blank_count = 0
    for line in lines:
        stripped = line.strip()
        if not stripped:
            blank_count += 1
            if blank_count <= 1:
                cleaned.append("")
        else:
            blank_count = 0
            cleaned.append(stripped)
    return "\n".join(cleaned).strip()


def extract_title(html: str) -> str:
    """Extract the <title> text."""
    soup = BeautifulSoup(html, "lxml")
    title_tag = soup.find("title")
    return title_tag.get_text(strip=True) if title_tag else ""


def extract_links(html: str, base_url: str) -> list[tuple[str, str]]:
    """Extract all <a href> links as (absolute_url, anchor_text) tuples."""
    from src.crawler.url_utils import resolve_url

    soup = BeautifulSoup(html, "lxml")
    links = []
    for a_tag in soup.find_all("a", href=True):
        href = a_tag["href"]
        resolved = resolve_url(base_url, href)
        if resolved:
            anchor = a_tag.get_text(strip=True)
            links.append((resolved, anchor))
    return links

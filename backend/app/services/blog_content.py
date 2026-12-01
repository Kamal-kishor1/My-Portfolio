import csv
import math
import re


_FRONT_MATTER = re.compile(r"\A---\s*\r?\n([\s\S]*?)\r?\n---\s*(?:\r?\n|\Z)")
_HTML_COMMENT = re.compile(r"\\?<!--[\s\S]*?-->")


def split_front_matter(content: str) -> tuple[str, str]:
    match = _FRONT_MATTER.match(content)
    if not match:
        return "", content
    return match.group(1), content[match.end():]


def extract_tags(content: str) -> list[str]:
    front_matter, _ = split_front_matter(content)
    match = re.search(r"^tags\s*:\s*(.+)$", front_matter, re.IGNORECASE | re.MULTILINE)
    if not match:
        raw = re.search(r"^Tags\s*:\s*(.+)$", content, re.IGNORECASE | re.MULTILINE)
        if not raw:
            return []
        value = raw.group(1).strip()
    else:
        value = match.group(1).strip()

    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    values = next(csv.reader([value], skipinitialspace=True), [])
    return [tag.strip().strip("'\"").strip() for tag in values if tag.strip().strip("'\"").strip()]


def rendered_markdown(content: str) -> str:
    _, body = split_front_matter(content)
    body = re.sub(r"^Tags\s*:\s*.*(?:\r?\n|$)", "", body, count=1, flags=re.IGNORECASE | re.MULTILINE)
    return _HTML_COMMENT.sub("", body)


def strip_markdown(text: str) -> str:
    text = re.sub(r"!\[([^]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"`{1,3}([^`]+)`{1,3}", r"\1", text)
    text = re.sub(r"[*_~>#|]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def first_paragraph_summary(content: str) -> str:
    body = rendered_markdown(content)
    paragraphs = re.split(r"\n\s*\n", body)
    for paragraph in paragraphs:
        value = paragraph.strip()
        if value and not value.startswith(("#", "```", "<")):
            return strip_markdown(value)[:320]
    return ""


def reading_time_minutes(content: str) -> int:
    body = rendered_markdown(content)
    words = len(re.findall(r"\b[\w’'-]+\b", strip_markdown(body)))
    return max(1, math.ceil(words / 200))

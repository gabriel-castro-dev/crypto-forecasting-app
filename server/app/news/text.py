"""Cleaning of titles and links, which come from outside and are never trusted."""

import html
import re
import unicodedata
from urllib.parse import urlsplit

MAX_TITLE = 300
_MAX_URL = 1000
_TAG = re.compile(r"</?[a-zA-Z!][^>]*>")
_MAX_ENCODINGS = 3


def clean_title(raw: str | None) -> str | None:
    """Plain text of a headline, or ``None`` when nothing is left.

    Without tags, entities, line breaks and invisible characters, including the ones that
    reverse the reading direction.
    """
    text = raw or ""
    for _ in range(_MAX_ENCODINGS):
        decoded = _TAG.sub(" ", html.unescape(text))
        if decoded == text:
            break
        text = decoded
    text = " ".join(text.split())
    text = "".join(char for char in text if not unicodedata.category(char).startswith("C"))
    if len(text) > MAX_TITLE:
        text = text[: MAX_TITLE - 1].rstrip() + "…"
    return text or None


def safe_url(raw: str | None, host: str, keep_query: bool = False) -> str | None:
    """The link if it is https on exactly ``host``; ``None`` otherwise.

    The query goes away by default: it only carries tracking, and would make the same
    article look like two.
    """
    text = (raw or "").strip()
    if len(text) > _MAX_URL or re.search(r"[\s\\\"'<>\x00-\x1f]", text):
        return None
    try:
        parts = urlsplit(text)
        allowed = parts.scheme == "https" and parts.netloc.lower() == host
    except ValueError:
        return None
    if not allowed or parts.path in ("", "/"):
        return None
    query = f"?{parts.query}" if keep_query and parts.query else ""
    return f"https://{host}{parts.path}{query}"

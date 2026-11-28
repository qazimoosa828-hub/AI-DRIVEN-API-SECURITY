"""URL sanitization and normalization utilities."""

import re
from urllib.parse import urlparse
from app.core.exceptions import BadRequestError


def sanitize_url(url: str | None) -> str:
    """Strip whitespace, control characters, and normalize a URL string."""
    if not url:
        return ""
    # Strip any whitespace and control chars (ASCII 0-31, 127-159)
    cleaned = re.sub(r"[\x00-\x20\x7f-\x9f\s]", "", str(url))
    return cleaned.rstrip("/")


def validate_and_normalize_url(url: str, allow_localhost: bool = True) -> str:
    """Validate and normalize a target URL.
    
    Ensures URL starts with http:// or https://, contains a valid netloc,
    and has no whitespace or control characters.
    """
    cleaned = sanitize_url(url)
    if not cleaned:
        raise BadRequestError("URL cannot be empty")

    parsed = urlparse(cleaned)
    if not parsed.scheme or parsed.scheme.lower() not in ("http", "https"):
        raise BadRequestError("URL must start with http:// or https://")

    if not parsed.netloc:
        raise BadRequestError("URL must contain a valid domain or host/port")

    # Check for any remaining whitespace or tab characters
    if any(ch in cleaned for ch in ["\t", "\n", "\r", " "]):
        raise BadRequestError("URL cannot contain whitespace or tab characters")

    return f"{parsed.scheme.lower()}://{parsed.netloc}{parsed.path}".rstrip("/")

"""HAR loading and entry parsing utilities."""

import contextlib
import re

from haralyzer import HarParser
from haralyzer.assets import HarEntry

from har_parser_mcp.cache import get_cache
from har_parser_mcp.models import EntryStatus, ResourceType

# MIME type to resource type mapping
MIME_TO_RESOURCE: dict[str, ResourceType] = {
    "application/json": ResourceType.XHR,
    "application/xml": ResourceType.XHR,
    "text/xml": ResourceType.XHR,
    "text/html": ResourceType.DOCUMENT,
    "application/xhtml+xml": ResourceType.DOCUMENT,
    "text/css": ResourceType.STYLESHEET,
    "image/": ResourceType.IMAGE,
    "font/": ResourceType.FONT,
    "application/font": ResourceType.FONT,
    "text/javascript": ResourceType.SCRIPT,
    "application/javascript": ResourceType.SCRIPT,
    "application/x-javascript": ResourceType.SCRIPT,
    "audio/": ResourceType.MEDIA,
    "video/": ResourceType.MEDIA,
}


def load_har(file_path: str) -> tuple[HarParser, list[HarEntry]]:
    """Load HAR file with caching.

    Args:
        file_path: Path to the HAR file

    Returns:
        Tuple of (HarParser, flat list of all entries)

    Raises:
        FileNotFoundError: If the file doesn't exist
        ValueError: If the file is not valid HAR format
    """
    cache = get_cache()
    return cache.get_or_load(file_path)


def get_entry_by_index(file_path: str, index: int) -> HarEntry:
    """Get a single entry by index with bounds checking.

    Args:
        file_path: Path to the HAR file
        index: Zero-based entry index

    Returns:
        The HarEntry at the specified index

    Raises:
        FileNotFoundError: If the file doesn't exist
        IndexError: If the index is out of bounds
    """
    _, entries = load_har(file_path)

    if index < 0 or index >= len(entries):
        raise IndexError(
            f"Entry index {index} out of bounds. Valid range: 0-{len(entries) - 1}"
        )

    return entries[index]


def classify_status(status: int | None, body_size: int = 0) -> EntryStatus:
    """Classify HTTP status into a category.

    Args:
        status: HTTP status code, or None/0 for network errors
        body_size: Response body size (-1 indicates incomplete)

    Returns:
        EntryStatus classification
    """
    # Network errors have no status or status=0
    if status is None or status == 0:
        return EntryStatus.NETWORK_ERROR

    # Incomplete requests have bodySize=-1
    if body_size == -1:
        return EntryStatus.INCOMPLETE

    # Standard HTTP status classification
    if 200 <= status < 300:
        return EntryStatus.SUCCESS
    if 300 <= status < 400:
        return EntryStatus.REDIRECT
    if 400 <= status < 500:
        return EntryStatus.CLIENT_ERROR
    if status >= 500:
        return EntryStatus.SERVER_ERROR

    # Informational (1xx) treated as success
    return EntryStatus.SUCCESS


def detect_resource_type(entry: HarEntry) -> ResourceType:
    """Determine resource type from Content-Type or URL pattern.

    Args:
        entry: HAR entry to analyze

    Returns:
        ResourceType classification
    """
    # Try Content-Type first
    content_type = ""
    with contextlib.suppress(AttributeError, KeyError):
        content_type = entry.response.mimeType or ""

    content_type = content_type.lower()

    # Check exact matches first
    for mime_pattern, resource_type in MIME_TO_RESOURCE.items():
        if mime_pattern.endswith("/"):
            # Prefix match for categories like "image/"
            if content_type.startswith(mime_pattern):
                return resource_type
        elif content_type.startswith(mime_pattern):
            return resource_type

    # Check URL patterns as fallback
    url = entry.url.lower()

    # Image extensions
    if re.search(r"\.(jpg|jpeg|png|gif|webp|svg|ico|bmp)(\?|$)", url):
        return ResourceType.IMAGE

    # Script extensions
    if re.search(r"\.js(\?|$)", url):
        return ResourceType.SCRIPT

    # Stylesheet extensions
    if re.search(r"\.css(\?|$)", url):
        return ResourceType.STYLESHEET

    # Font extensions
    if re.search(r"\.(woff2?|ttf|otf|eot)(\?|$)", url):
        return ResourceType.FONT

    # Document extensions
    if re.search(r"\.(html?|xhtml)(\?|$)", url):
        return ResourceType.DOCUMENT

    # WebSocket
    if url.startswith("ws://") or url.startswith("wss://"):
        return ResourceType.WEBSOCKET

    # XHR heuristics - API endpoints
    if "/api/" in url or url.endswith("/graphql"):
        return ResourceType.XHR

    return ResourceType.OTHER


def get_status_code(entry: HarEntry) -> int | None:
    """Safely get status code from entry.

    Args:
        entry: HAR entry

    Returns:
        HTTP status code or None if not available
    """
    try:
        status = entry.response.status
        return status if status and status > 0 else None
    except (AttributeError, KeyError):
        return None


def get_body_size(entry: HarEntry) -> int:
    """Safely get response body size from entry.

    Args:
        entry: HAR entry

    Returns:
        Body size in bytes, or -1 if incomplete
    """
    try:
        size = entry.response.bodySize
        return size if size is not None else 0
    except (AttributeError, KeyError):
        return 0


def get_entry_time(entry: HarEntry) -> float:
    """Get total request time in milliseconds.

    Args:
        entry: HAR entry

    Returns:
        Total time in milliseconds
    """
    try:
        return float(entry.time or 0)
    except (AttributeError, KeyError, TypeError):
        return 0.0


def get_headers_dict(headers_list: list[dict[str, str]] | None) -> dict[str, str]:
    """Convert HAR headers list to dictionary.

    Args:
        headers_list: List of {name, value} dicts

    Returns:
        Dictionary mapping header names to values
    """
    if not headers_list:
        return {}

    result: dict[str, str] = {}
    for header in headers_list:
        name = header.get("name", "")
        value = header.get("value", "")
        if name:
            # Handle duplicate headers by joining with comma
            if name in result:
                result[name] = f"{result[name]}, {value}"
            else:
                result[name] = value
    return result

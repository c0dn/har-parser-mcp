"""Formatting utilities for response bodies and output."""

import json

# Default max size for body content (2KB)
DEFAULT_MAX_BODY_SIZE = 2048


def format_response_body(
    text: str | None,
    content_type: str | None,
    max_size: int = DEFAULT_MAX_BODY_SIZE,
) -> tuple[str, bool]:
    """Format response body for display.

    - Pretty-prints JSON responses
    - Truncates large responses
    - Returns HTML as-is (truncated if needed)

    Args:
        text: Raw response body text
        content_type: MIME type of the response
        max_size: Maximum size before truncation

    Returns:
        Tuple of (formatted body, was_truncated)
    """
    if not text:
        return "", False

    content_type = (content_type or "").lower()
    was_truncated = False

    # Try to parse and pretty-print JSON
    if "json" in content_type or "application/json" in content_type:
        try:
            parsed = json.loads(text)
            formatted = json.dumps(parsed, indent=2, ensure_ascii=False)
            text = formatted
        except (json.JSONDecodeError, TypeError):
            pass  # Keep original text if not valid JSON

    # Truncate if too large
    if len(text) > max_size:
        text = truncate_text(text, max_size)
        was_truncated = True

    return text, was_truncated


def truncate_text(text: str, max_size: int = DEFAULT_MAX_BODY_SIZE) -> str:
    """Truncate text to max size with indicator.

    Args:
        text: Text to truncate
        max_size: Maximum length

    Returns:
        Truncated text with indicator
    """
    if len(text) <= max_size:
        return text

    remaining = len(text) - max_size
    return f"{text[:max_size]}\n\n... [TRUNCATED - {remaining} more characters]"


def format_size(size_bytes: int) -> str:
    """Format byte size for human readability.

    Args:
        size_bytes: Size in bytes

    Returns:
        Human-readable size string (e.g., "1.5 MB")
    """
    if size_bytes < 0:
        return "unknown"

    if size_bytes < 1024:
        return f"{size_bytes} B"

    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"

    if size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"

    return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"


def format_duration(ms: float) -> str:
    """Format milliseconds for human readability.

    Args:
        ms: Duration in milliseconds

    Returns:
        Human-readable duration string
    """
    if ms < 0:
        return "unknown"

    if ms < 1000:
        return f"{ms:.0f}ms"

    if ms < 60000:
        return f"{ms / 1000:.2f}s"

    minutes = int(ms / 60000)
    seconds = (ms % 60000) / 1000
    return f"{minutes}m {seconds:.1f}s"

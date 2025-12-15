"""Security utilities for header redaction and sensitive data masking."""

# Headers that should be redacted by default
SENSITIVE_HEADERS: set[str] = {
    "authorization",
    "cookie",
    "set-cookie",
    "x-api-key",
    "x-auth-token",
    "x-access-token",
    "x-csrf-token",
    "x-xsrf-token",
    "proxy-authorization",
    "www-authenticate",
    "x-amz-security-token",
    "x-api-secret",
}


def redact_headers(
    headers: dict[str, str], unsafe: bool = False
) -> tuple[dict[str, str], list[str]]:
    """Redact sensitive headers unless unsafe mode is enabled.

    Args:
        headers: Dictionary of header names to values
        unsafe: If True, don't redact any headers

    Returns:
        Tuple of (redacted headers dict, list of redacted header names)
    """
    if unsafe:
        return headers.copy(), []

    redacted: dict[str, str] = {}
    redacted_names: list[str] = []

    for name, value in headers.items():
        lower_name = name.lower()

        if lower_name in SENSITIVE_HEADERS:
            redacted[name] = mask_sensitive_value(value)
            redacted_names.append(name)
        else:
            redacted[name] = value

    return redacted, redacted_names


def mask_sensitive_value(value: str, visible_chars: int = 10) -> str:
    """Mask a sensitive value, showing only the beginning.

    Args:
        value: The value to mask
        visible_chars: Number of characters to leave visible

    Returns:
        Masked value like "Bearer eyJ...[REDACTED]"
    """
    if not value:
        return "[REDACTED]"

    # For Bearer tokens, preserve the "Bearer " prefix
    if value.lower().startswith("bearer "):
        prefix = value[:7]  # "Bearer "
        rest = value[7:]
        if len(rest) <= visible_chars:
            return f"{prefix}[REDACTED]"
        return f"{prefix}{rest[:visible_chars]}...[REDACTED]"

    # For other values, just show beginning
    if len(value) <= visible_chars:
        return "[REDACTED]"

    return f"{value[:visible_chars]}...[REDACTED]"


def is_sensitive_header(header_name: str) -> bool:
    """Check if a header name is considered sensitive.

    Args:
        header_name: The header name to check

    Returns:
        True if the header is sensitive
    """
    return header_name.lower() in SENSITIVE_HEADERS

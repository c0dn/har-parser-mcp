"""Tool D: generate_curl_command - Convert request to cURL for reproduction."""

import shlex

from har_parser_mcp.models import CurlCommand
from har_parser_mcp.utils.parsing import get_entry_by_index, get_headers_dict
from har_parser_mcp.utils.security import redact_headers


def generate_curl_command(
    file_path: str,
    entry_index: int,
    unsafe: bool = False,
) -> CurlCommand:
    """Convert a HAR request to a cURL command.

    By default, sensitive headers (Authorization, Cookie, etc.) are redacted.
    Use unsafe=True to include all headers (with a warning).

    Args:
        file_path: Path to the .har file
        entry_index: Zero-based index of the entry
        unsafe: If True, include sensitive headers without redaction

    Returns:
        CurlCommand with the generated command and redaction info

    Raises:
        FileNotFoundError: If the file doesn't exist
        IndexError: If the entry index is out of bounds
    """
    entry = get_entry_by_index(file_path, entry_index)
    request = entry.request

    # Build curl command parts
    parts: list[str] = ["curl"]

    # Method
    method = request.method if request else "GET"
    if method != "GET":
        parts.append(f"-X {method}")

    # URL
    url = entry.url or ""
    parts.append(shlex.quote(url))

    # Headers
    headers: dict[str, str] = {}
    try:
        headers_list = request.get("headers", [])
        headers = get_headers_dict(headers_list)
    except (AttributeError, KeyError):
        pass

    # Filter out pseudo-headers and host (curl handles these)
    headers_to_skip = {":method", ":path", ":scheme", ":authority", "host"}
    filtered_headers = {
        k: v for k, v in headers.items() if k.lower() not in headers_to_skip
    }

    # Redact sensitive headers - get list of what would be redacted before deciding
    _, would_be_redacted = redact_headers(filtered_headers, unsafe=False)
    redacted_headers_dict, redacted_names = redact_headers(
        filtered_headers, unsafe=unsafe
    )

    # Add headers to command
    for name, value in redacted_headers_dict.items():
        parts.append(f"-H {shlex.quote(f'{name}: {value}')}")

    # Request body
    try:
        post_data = request.get("postData", {})
        if post_data:
            text = post_data.get("text", "")
            if text:
                # Use --data-raw for exact body
                parts.append(f"--data-raw {shlex.quote(text)}")
    except (AttributeError, KeyError):
        pass

    # Construct command string
    command = " \\\n  ".join(parts)

    # Warning for unsafe mode - show if unsafe AND there were sensitive headers
    warning = None
    if unsafe and would_be_redacted:
        warning = (
            "UNSAFE MODE: Sensitive headers are included in this command. "
            "Do not share this command or store it in logs."
        )

    return CurlCommand(
        command=command,
        redacted_headers=redacted_names,
        warning=warning,
    )

"""Tool C: get_entry_details - Full deep-dive into a single request."""

import contextlib

from har_parser_mcp.models import EntryDetails, EntryStatus, TimingDetails
from har_parser_mcp.utils.formatting import format_response_body
from har_parser_mcp.utils.parsing import (
    classify_status,
    get_body_size,
    get_entry_by_index,
    get_headers_dict,
    get_status_code,
)


def get_entry_details(file_path: str, entry_index: int) -> EntryDetails:
    """Get full request/response details for a specific entry.

    Provides complete information including:
    - Full request/response headers
    - Cookies
    - Request body (POST data)
    - Response body (formatted if JSON, truncated if large)
    - Detailed timing breakdown

    Args:
        file_path: Path to the .har file
        entry_index: Zero-based index of the entry (from search results)

    Returns:
        EntryDetails with full request/response information

    Raises:
        FileNotFoundError: If the file doesn't exist
        IndexError: If the entry index is out of bounds
    """
    entry = get_entry_by_index(file_path, entry_index)

    # Extract request info
    request = entry.request
    url = entry.url or ""
    method = request.method if request else "GET"
    http_version = ""

    with contextlib.suppress(AttributeError, KeyError):
        http_version = request.httpVersion or ""

    # Extract response info
    response = entry.response
    status = get_status_code(entry)
    status_text = ""
    body_size = get_body_size(entry)
    status_category = classify_status(status, body_size)

    with contextlib.suppress(AttributeError, KeyError):
        status_text = response.statusText or ""

    # Handle network errors
    if status_category == EntryStatus.NETWORK_ERROR:
        status_text = "Network Error / Cancelled"

    # Server IP
    server_ip = None
    with contextlib.suppress(AttributeError, KeyError):
        server_ip = entry.serverAddress

    # Request headers
    request_headers: dict[str, str] = {}
    try:
        headers_list = request.get("headers", [])
        request_headers = get_headers_dict(headers_list)
    except (AttributeError, KeyError):
        pass

    # Request cookies
    request_cookies: list[dict[str, str]] = []
    with contextlib.suppress(AttributeError, KeyError):
        request_cookies = request.get("cookies", []) or []

    # Request body (POST data)
    request_body = None
    try:
        post_data = request.get("postData", {})
        if post_data:
            request_body = post_data.get("text", "")
    except (AttributeError, KeyError):
        pass

    # Query parameters
    query_params: list[dict[str, str]] = []
    with contextlib.suppress(AttributeError, KeyError):
        query_params = request.get("queryString", []) or []

    # Response headers
    response_headers: dict[str, str] = {}
    try:
        headers_list = response.get("headers", [])
        response_headers = get_headers_dict(headers_list)
    except (AttributeError, KeyError):
        pass

    # Response cookies
    response_cookies: list[dict[str, str]] = []
    with contextlib.suppress(AttributeError, KeyError):
        response_cookies = response.get("cookies", []) or []

    # Response body
    response_body = ""
    response_body_truncated = False
    content_type = None

    try:
        content = response.get("content", {}) or {}
        content_type = content.get("mimeType", "")
        text = content.get("text", "")

        if text:
            response_body, response_body_truncated = format_response_body(
                text, content_type
            )
    except (AttributeError, KeyError):
        pass

    # Content size
    content_size = 0
    try:
        content = response.get("content", {}) or {}
        content_size = content.get("size", 0) or 0
    except (AttributeError, KeyError):
        pass

    # Timings
    timings_data = entry.timings or {}
    blocked = timings_data.get("blocked", -1)
    dns = timings_data.get("dns", -1)
    connect = timings_data.get("connect", -1)
    ssl = timings_data.get("ssl", -1)
    send = timings_data.get("send", -1)
    wait = timings_data.get("wait", -1)
    receive = timings_data.get("receive", -1)

    # Calculate totals
    total_time = float(entry.time or 0)

    # Server response time = wait + receive (TTFB + download)
    server_response_time = 0.0
    if wait >= 0:
        server_response_time += wait
    if receive >= 0:
        server_response_time += receive

    timings = TimingDetails(
        blocked=blocked,
        dns=dns,
        connect=connect,
        ssl=ssl,
        send=send,
        wait=wait,
        receive=receive,
        total=total_time,
        server_response_time=server_response_time,
    )

    # Start time
    started_at = None
    try:
        if entry.startTime:
            started_at = entry.startTime.isoformat()
    except (AttributeError, KeyError):
        pass

    return EntryDetails(
        index=entry_index,
        url=url,
        method=method,
        http_version=http_version,
        status=status,
        status_text=status_text,
        status_category=status_category,
        server_ip=server_ip,
        request_headers=request_headers,
        request_cookies=request_cookies,
        request_body=request_body,
        query_params=query_params,
        response_headers=response_headers,
        response_cookies=response_cookies,
        response_body=response_body,
        response_body_truncated=response_body_truncated,
        content_type=content_type,
        content_size=content_size,
        timings=timings,
        started_at=started_at,
    )

"""Tool B: search_har_entries - Filter and search HAR entries."""

import re

from har_parser_mcp.models import EntrySearchResult, EntryStatus, ResourceType
from har_parser_mcp.utils.parsing import (
    classify_status,
    detect_resource_type,
    get_body_size,
    get_entry_time,
    get_status_code,
    load_har,
)


def search_har_entries(
    file_path: str,
    query: str | None = None,
    resource_type: str | None = None,
    has_error: bool | None = None,
    status_code: int | None = None,
) -> list[EntrySearchResult]:
    """Search and filter HAR entries.

    Args:
        file_path: Path to the .har file
        query: Regex pattern to match against URL or request body
        resource_type: Filter by resource type (xhr, document, stylesheet,
            image, font, script, media)
        has_error: If True, only return 4xx/5xx or failed requests
        status_code: Filter by specific HTTP status code

    Returns:
        List of matching entries with summary info

    Raises:
        FileNotFoundError: If the file doesn't exist
        ValueError: If the file is not valid HAR format or invalid regex
    """
    _, entries = load_har(file_path)

    # Compile regex if provided
    pattern: re.Pattern[str] | None = None
    if query:
        try:
            pattern = re.compile(query, re.IGNORECASE)
        except re.error as e:
            raise ValueError(f"Invalid regex pattern: {e}") from e

    # Parse resource type filter
    resource_filter: ResourceType | None = None
    if resource_type:
        try:
            resource_filter = ResourceType(resource_type.lower())
        except ValueError:
            valid_types = ", ".join(rt.value for rt in ResourceType)
            raise ValueError(
                f"Invalid resource type: {resource_type}. Valid types: {valid_types}"
            ) from None

    results: list[EntrySearchResult] = []

    for index, entry in enumerate(entries):
        # Get entry properties
        status = get_status_code(entry)
        body_size = get_body_size(entry)
        status_category = classify_status(status, body_size)
        entry_resource_type = detect_resource_type(entry)
        url = entry.url or ""
        method = entry.request.method if entry.request else "GET"
        time_ms = get_entry_time(entry)

        # Apply filters

        # Status code filter
        if status_code is not None and status != status_code:
            continue

        # Error filter
        if has_error is not None:
            is_error = status_category in (
                EntryStatus.CLIENT_ERROR,
                EntryStatus.SERVER_ERROR,
                EntryStatus.NETWORK_ERROR,
                EntryStatus.INCOMPLETE,
            )
            if has_error and not is_error:
                continue
            if not has_error and is_error:
                continue

        # Resource type filter
        if resource_filter is not None and entry_resource_type != resource_filter:
            continue

        # Query filter - search URL and request body
        if pattern is not None:
            match_found = False

            # Search URL
            if pattern.search(url):
                match_found = True

            # Search request body if not found in URL
            if not match_found:
                try:
                    post_data = entry.request.get("postData", {})
                    if post_data:
                        text = post_data.get("text", "")
                        if text and pattern.search(text):
                            match_found = True
                except (AttributeError, KeyError):
                    pass

            if not match_found:
                continue

        # Entry passed all filters
        results.append(
            EntrySearchResult(
                index=index,
                method=method,
                url=url,
                status=status,
                status_category=status_category,
                time_ms=time_ms,
                size_bytes=max(body_size, 0),
                resource_type=entry_resource_type,
            )
        )

    return results

"""Tool A: read_har_metadata - HAR file health summary dashboard."""

from har_parser_mcp.models import HarMetadata
from har_parser_mcp.utils.parsing import (
    classify_status,
    get_body_size,
    get_entry_time,
    get_status_code,
    load_har,
)


def read_har_metadata(file_path: str) -> HarMetadata:
    """Parse HAR file and return a high-level health dashboard.

    Provides summary statistics including:
    - Total entries and pages
    - Capture duration
    - Size totals (body size and transferred)
    - Status code distribution
    - Error and incomplete request counts

    Args:
        file_path: Path to the .har file

    Returns:
        HarMetadata with summary statistics

    Raises:
        FileNotFoundError: If the file doesn't exist
        ValueError: If the file is not valid HAR format
    """
    parser, entries = load_har(file_path)

    # Get HAR metadata - har_data is the log object directly
    version = "1.2"
    creator = "unknown"

    try:
        # haralyzer's har_data is the log object, not {log: ...}
        log = parser.har_data
        version = log.get("version", "1.2")
        creator_info = log.get("creator", {})
        creator = creator_info.get("name", "unknown")
        if creator_info.get("version"):
            creator = f"{creator} {creator_info.get('version')}"
    except (AttributeError, KeyError):
        pass

    # Calculate statistics
    total_entries = len(entries)
    total_pages = len(parser.pages)

    # Initialize counters
    status_counts: dict[str, int] = {
        "2xx": 0,
        "3xx": 0,
        "4xx": 0,
        "5xx": 0,
        "network_error": 0,
        "incomplete": 0,
    }
    size_total = 0
    size_transferred = 0
    error_count = 0
    incomplete_count = 0
    network_error_count = 0

    # Track timing for duration calculation
    start_times: list[float] = []
    end_times: list[float] = []

    for entry in entries:
        # Get status and classify
        status = get_status_code(entry)
        body_size = get_body_size(entry)
        status_category = classify_status(status, body_size)

        # Update status counts
        if status_category.value == "network_error":
            status_counts["network_error"] += 1
            network_error_count += 1
        elif status_category.value == "incomplete":
            status_counts["incomplete"] += 1
            incomplete_count += 1
        elif status is not None:
            if 200 <= status < 300:
                status_counts["2xx"] += 1
            elif 300 <= status < 400:
                status_counts["3xx"] += 1
            elif 400 <= status < 500:
                status_counts["4xx"] += 1
                error_count += 1
            elif status >= 500:
                status_counts["5xx"] += 1
                error_count += 1

        # Sum sizes
        if body_size > 0:
            size_total += body_size

        # Get transferred size (Chrome HAR specific)
        try:
            transfer_size = entry.response.get("_transferSize", 0)
            if transfer_size and transfer_size > 0:
                size_transferred += transfer_size
        except (AttributeError, KeyError):
            pass

        # Track timing
        entry_time = get_entry_time(entry)
        try:
            start_time = entry.startTime
            if start_time:
                start_times.append(start_time.timestamp() * 1000)
                end_times.append(start_time.timestamp() * 1000 + entry_time)
        except (AttributeError, KeyError):
            pass

    # Calculate duration
    duration_ms = 0.0
    if start_times and end_times:
        duration_ms = max(end_times) - min(start_times)

    # If no transferred size data, use body size as approximation
    if size_transferred == 0:
        size_transferred = size_total

    return HarMetadata(
        file_path=file_path,
        version=version,
        creator=creator,
        total_entries=total_entries,
        total_pages=total_pages,
        duration_ms=duration_ms,
        size_total=size_total,
        size_transferred=size_transferred,
        status_counts=status_counts,
        error_count=error_count,
        incomplete_count=incomplete_count,
        network_error_count=network_error_count,
    )

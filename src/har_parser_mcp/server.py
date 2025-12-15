"""HAR Parser MCP Server - Parse and analyze HTTP Archive (HAR) files."""

from mcp.server.fastmcp import FastMCP

from har_parser_mcp.models import (
    CurlCommand,
    EntryDetails,
    EntrySearchResult,
    ExtractedBinary,
    HarMetadata,
)
from har_parser_mcp.tools.binary import (
    extract_binary_content as _extract_binary_content,
)
from har_parser_mcp.tools.curl import generate_curl_command as _generate_curl_command
from har_parser_mcp.tools.details import get_entry_details as _get_entry_details
from har_parser_mcp.tools.metadata import read_har_metadata as _read_har_metadata
from har_parser_mcp.tools.search import search_har_entries as _search_har_entries

# Create the MCP server
mcp = FastMCP(
    name="har-parser-mcp",
    instructions=(
        "A FastMCP server for parsing and analyzing HAR (HTTP Archive) files. "
        "Use read_har_metadata for an overview, search_har_entries to find "
        "requests, get_entry_details for full information, generate_curl_command "
        "to reproduce requests, and extract_binary_content to save binary responses."
    ),
)


@mcp.tool()
def read_har_metadata(file_path: str) -> HarMetadata:
    """Parse HAR file and return a high-level health dashboard.

    Provides summary statistics including total entries, pages, capture duration,
    size totals, status code distribution, and error/incomplete request counts.

    Args:
        file_path: Path to the .har file

    Returns:
        Summary statistics about the HAR file
    """
    return _read_har_metadata(file_path)


@mcp.tool()
def search_har_entries(
    file_path: str,
    query: str | None = None,
    resource_type: str | None = None,
    has_error: bool | None = None,
    status_code: int | None = None,
) -> list[EntrySearchResult]:
    """Search and filter HAR entries.

    Find specific requests using regex patterns, resource types, or error filters.
    Returns a lightweight list suitable for identifying entries to inspect further.

    Args:
        file_path: Path to the .har file
        query: Regex pattern to match against URL or request body
        resource_type: Filter by type (xhr, document, stylesheet, image, font,
            script, media)
        has_error: If True, only return 4xx/5xx or failed requests
        status_code: Filter by specific HTTP status code

    Returns:
        List of matching entries with index, method, URL, status, and timing
    """
    return _search_har_entries(
        file_path=file_path,
        query=query,
        resource_type=resource_type,
        has_error=has_error,
        status_code=status_code,
    )


@mcp.tool()
def get_entry_details(file_path: str, entry_index: int) -> EntryDetails:
    """Get full request/response details for a specific entry.

    Deep-dive into a single request showing headers, cookies, request/response bodies,
    and detailed timing breakdown. JSON responses are automatically formatted.

    Args:
        file_path: Path to the .har file
        entry_index: Zero-based index of the entry (from search results)

    Returns:
        Complete request/response information including formatted body and timings
    """
    return _get_entry_details(file_path=file_path, entry_index=entry_index)


@mcp.tool()
def generate_curl_command(
    file_path: str,
    entry_index: int,
    unsafe: bool = False,
) -> CurlCommand:
    """Convert a HAR request to a cURL command for reproduction.

    Generates a curl command that can reproduce the request. By default,
    sensitive headers (Authorization, Cookie, etc.) are redacted for security.

    Args:
        file_path: Path to the .har file
        entry_index: Zero-based index of the entry
        unsafe: If True, include sensitive headers without redaction (use with caution)

    Returns:
        The cURL command string and info about redacted headers
    """
    return _generate_curl_command(
        file_path=file_path,
        entry_index=entry_index,
        unsafe=unsafe,
    )


@mcp.tool()
def extract_binary_content(file_path: str, entry_index: int) -> ExtractedBinary:
    """Decode base64 binary response and save to a temp file.

    Extracts binary content (images, PDFs, fonts, etc.) from HAR responses
    that are encoded in base64 format and saves them to a temporary file.

    Args:
        file_path: Path to the .har file
        entry_index: Zero-based index of the entry

    Returns:
        Path to the extracted file and metadata (mime type, size)
    """
    return _extract_binary_content(file_path=file_path, entry_index=entry_index)


@mcp.resource("config://app")
def get_config() -> dict[str, str]:
    """Provide application configuration."""
    return {
        "name": "har-parser-mcp",
        "version": "0.1.0",
    }


if __name__ == "__main__":
    mcp.run()

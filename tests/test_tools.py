"""Tests for HAR Parser MCP tools."""

import os
from pathlib import Path

import pytest

from har_parser_mcp.cache import get_cache
from har_parser_mcp.models import EntryStatus, ResourceType
from har_parser_mcp.tools.binary import extract_binary_content
from har_parser_mcp.tools.curl import generate_curl_command
from har_parser_mcp.tools.details import get_entry_details
from har_parser_mcp.tools.metadata import read_har_metadata
from har_parser_mcp.tools.search import search_har_entries


class TestReadHarMetadata:
    """Tests for read_har_metadata tool."""

    def test_basic_metadata(self, har_file: Path) -> None:
        """Test basic metadata extraction."""
        result = read_har_metadata(str(har_file))

        assert result.version == "1.2"
        assert "Chrome DevTools" in result.creator
        assert result.total_entries == 8
        assert result.total_pages == 1

    def test_status_counts(self, har_file: Path) -> None:
        """Test status code counting."""
        result = read_har_metadata(str(har_file))

        # 4 successful (200): entries 0, 4, 5, 6 (entry 3 incomplete, bodySize=-1)
        assert result.status_counts["2xx"] == 4
        # 1 client error (404): entry 1
        assert result.status_counts["4xx"] == 1
        # 1 server error (500): entry 7
        assert result.status_counts["5xx"] == 1
        # 1 network error (status=0): entry 2
        assert result.status_counts["network_error"] == 1
        # 1 incomplete (bodySize=-1 with 200): entry 3
        assert result.status_counts["incomplete"] == 1

    def test_error_counts(self, har_file: Path) -> None:
        """Test error and incomplete counting."""
        result = read_har_metadata(str(har_file))

        # 4xx + 5xx = 2
        assert result.error_count == 2
        # bodySize=-1: 1 (entry 3 has status=200 but bodySize=-1)
        assert result.incomplete_count == 1
        # status=0: 1
        assert result.network_error_count == 1

    def test_file_not_found(self) -> None:
        """Test error on missing file."""
        with pytest.raises(FileNotFoundError):
            read_har_metadata("/nonexistent/file.har")

    def test_empty_har(self, empty_har_file: Path) -> None:
        """Test with empty HAR file."""
        result = read_har_metadata(str(empty_har_file))

        assert result.total_entries == 0
        assert result.total_pages == 0


class TestSearchHarEntries:
    """Tests for search_har_entries tool."""

    def setup_method(self) -> None:
        """Clear cache before each test."""
        get_cache().clear()

    def test_search_all(self, har_file: Path) -> None:
        """Test search without filters returns all entries."""
        results = search_har_entries(str(har_file))
        assert len(results) == 8

    def test_search_by_query(self, har_file: Path) -> None:
        """Test regex query matching."""
        # Search for API endpoints
        results = search_har_entries(str(har_file), query="api\\.example\\.com")
        assert len(results) == 4  # entries 0, 1, 2, 7

        # Search for users endpoint
        results = search_har_entries(str(har_file), query="/users/")
        assert len(results) == 1
        assert results[0].index == 0

    def test_search_by_status_code(self, har_file: Path) -> None:
        """Test filtering by exact status code."""
        results = search_har_entries(str(har_file), status_code=404)
        assert len(results) == 1
        assert results[0].status == 404
        assert results[0].index == 1

    def test_search_by_has_error(self, har_file: Path) -> None:
        """Test filtering for error responses."""
        results = search_har_entries(str(har_file), has_error=True)
        # 404 (entry 1), network error (entry 2), incomplete (entry 3), 500 (entry 7)
        assert len(results) == 4

    def test_search_by_resource_type(self, har_file: Path) -> None:
        """Test filtering by resource type."""
        # Images
        results = search_har_entries(str(har_file), resource_type="image")
        assert len(results) == 1
        assert results[0].resource_type == ResourceType.IMAGE

        # Stylesheets
        results = search_har_entries(str(har_file), resource_type="stylesheet")
        assert len(results) == 1
        assert "styles.css" in results[0].url

    def test_search_combined_filters(self, har_file: Path) -> None:
        """Test combining multiple filters."""
        results = search_har_entries(
            str(har_file),
            query="cdn\\.example\\.com",
            has_error=False,
        )
        # CDN entries that are successful: 4, 5, 6 (3 is incomplete)
        assert len(results) == 3

    def test_invalid_regex(self, har_file: Path) -> None:
        """Test error on invalid regex."""
        with pytest.raises(ValueError, match="Invalid regex"):
            search_har_entries(str(har_file), query="[invalid")

    def test_invalid_resource_type(self, har_file: Path) -> None:
        """Test error on invalid resource type."""
        with pytest.raises(ValueError, match="Invalid resource type"):
            search_har_entries(str(har_file), resource_type="invalid")


class TestGetEntryDetails:
    """Tests for get_entry_details tool."""

    def setup_method(self) -> None:
        """Clear cache before each test."""
        get_cache().clear()

    def test_basic_details(self, har_file: Path) -> None:
        """Test basic entry details extraction."""
        result = get_entry_details(str(har_file), 0)

        assert result.index == 0
        assert result.url == "https://api.example.com/users/123"
        assert result.method == "GET"
        assert result.status == 200
        assert result.status_category == EntryStatus.SUCCESS

    def test_request_headers(self, har_file: Path) -> None:
        """Test request header extraction."""
        result = get_entry_details(str(har_file), 0)

        assert "Accept" in result.request_headers
        assert result.request_headers["Accept"] == "application/json"
        assert "Authorization" in result.request_headers

    def test_response_body_formatting(self, har_file: Path) -> None:
        """Test JSON response body formatting."""
        result = get_entry_details(str(har_file), 0)

        # JSON should be pretty-printed
        assert "id" in result.response_body
        assert "Test User" in result.response_body

    def test_query_params(self, har_file: Path) -> None:
        """Test query parameter extraction."""
        result = get_entry_details(str(har_file), 0)

        assert len(result.query_params) == 1
        assert result.query_params[0]["name"] == "include"
        assert result.query_params[0]["value"] == "profile"

    def test_timings(self, har_file: Path) -> None:
        """Test timing extraction."""
        result = get_entry_details(str(har_file), 0)

        assert result.timings.wait == 80
        assert result.timings.receive == 18.5
        assert result.timings.server_response_time == 98.5  # wait + receive

    def test_network_error_details(self, har_file: Path) -> None:
        """Test details for network error entry."""
        result = get_entry_details(str(har_file), 2)

        assert result.status is None or result.status == 0
        assert result.status_category == EntryStatus.NETWORK_ERROR
        assert "Network Error" in result.status_text

    def test_index_out_of_bounds(self, har_file: Path) -> None:
        """Test error on invalid index."""
        with pytest.raises(IndexError):
            get_entry_details(str(har_file), 100)


class TestGenerateCurlCommand:
    """Tests for generate_curl_command tool."""

    def setup_method(self) -> None:
        """Clear cache before each test."""
        get_cache().clear()

    def test_basic_curl(self, har_file: Path) -> None:
        """Test basic curl command generation."""
        result = generate_curl_command(str(har_file), 0)

        assert "curl" in result.command
        assert "https://api.example.com/users/123" in result.command

    def test_header_redaction(self, har_file: Path) -> None:
        """Test sensitive header redaction by default."""
        result = generate_curl_command(str(har_file), 0)

        # Authorization should be redacted
        assert "Authorization" in result.redacted_headers
        # The full token should not appear
        assert "eyJhbGciOiJIUzI1NiJ9.secret" not in result.command
        assert "[REDACTED]" in result.command

    def test_unsafe_mode(self, har_file: Path) -> None:
        """Test unsafe mode includes all headers."""
        result = generate_curl_command(str(har_file), 0, unsafe=True)

        # Should include full token (the token from fixture)
        assert "eyJhbGciOiJIUzI1NiJ9.secret" in result.command
        # Should have warning
        assert result.warning is not None
        assert "UNSAFE" in result.warning

    def test_post_data(self, har_file: Path) -> None:
        """Test POST request with body."""
        result = generate_curl_command(str(har_file), 2)

        assert "-X POST" in result.command
        assert "--data-raw" in result.command
        assert "action" in result.command


class TestExtractBinaryContent:
    """Tests for extract_binary_content tool."""

    def setup_method(self) -> None:
        """Clear cache before each test."""
        get_cache().clear()

    def test_extract_image(self, har_file: Path) -> None:
        """Test extracting base64 encoded image."""
        result = extract_binary_content(str(har_file), 4)

        assert result.mime_type == "image/png"
        assert result.size_bytes > 0
        assert result.file_path.endswith(".png")
        assert os.path.exists(result.file_path)

        # Clean up
        os.unlink(result.file_path)

    def test_not_base64(self, har_file: Path) -> None:
        """Test error when content is not base64 encoded."""
        with pytest.raises(ValueError, match="not base64 encoded"):
            extract_binary_content(str(har_file), 0)

    def test_warning_included(self, har_file: Path) -> None:
        """Test that cleanup warning is included."""
        result = extract_binary_content(str(har_file), 4)

        assert result.warning is not None
        assert "temp" in result.warning.lower()

        # Clean up
        os.unlink(result.file_path)


class TestCache:
    """Tests for HAR caching."""

    def setup_method(self) -> None:
        """Clear cache before each test."""
        get_cache().clear()

    def test_cache_reuse(self, har_file: Path) -> None:
        """Test that cache is reused for same file."""
        cache = get_cache()

        # First call should cache
        read_har_metadata(str(har_file))
        assert cache.cache_size == 1

        # Second call should reuse cache
        read_har_metadata(str(har_file))
        assert cache.cache_size == 1

    def test_cache_invalidation_on_change(self, har_file: Path) -> None:
        """Test that cache invalidates when file changes."""
        import json
        import time

        get_cache()

        # First call
        result1 = read_har_metadata(str(har_file))
        assert result1.total_entries == 8

        # Modify file (need to ensure mtime changes)
        time.sleep(0.1)
        data = json.loads(har_file.read_text())
        # Duplicate first entry
        data["log"]["entries"].append(data["log"]["entries"][0])
        har_file.write_text(json.dumps(data))

        # Should detect change and reload
        result2 = read_har_metadata(str(har_file))
        assert result2.total_entries == 9

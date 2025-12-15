"""Pydantic models for HAR parser tool inputs and outputs."""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ResourceType(str, Enum):
    """HTTP resource types for filtering."""

    XHR = "xhr"
    DOCUMENT = "document"
    STYLESHEET = "stylesheet"
    IMAGE = "image"
    FONT = "font"
    SCRIPT = "script"
    MEDIA = "media"
    WEBSOCKET = "websocket"
    OTHER = "other"


class EntryStatus(str, Enum):
    """Classified entry status for grouping."""

    SUCCESS = "success"  # 2xx
    REDIRECT = "redirect"  # 3xx
    CLIENT_ERROR = "client_error"  # 4xx
    SERVER_ERROR = "server_error"  # 5xx
    NETWORK_ERROR = "network_error"  # status=0 or null
    INCOMPLETE = "incomplete"  # bodySize=-1


# Tool A: read_har_metadata output
class HarMetadata(BaseModel):
    """Summary dashboard for a HAR file."""

    file_path: str
    version: str
    creator: str
    total_entries: int
    total_pages: int
    duration_ms: float = Field(description="Total capture duration in milliseconds")
    size_total: int = Field(description="Total response body size in bytes")
    size_transferred: int = Field(
        description="Total transferred size in bytes (compressed)"
    )
    status_counts: dict[str, int] = Field(
        description="Request counts by status category (2xx, 3xx, 4xx, 5xx, errors)"
    )
    error_count: int = Field(description="Count of 4xx/5xx responses")
    incomplete_count: int = Field(
        description="Count of incomplete/dropped requests (bodySize=-1)"
    )
    network_error_count: int = Field(
        description="Count of network errors (status=0 or null)"
    )


# Tool B: search_har_entries output
class EntrySearchResult(BaseModel):
    """Lightweight search result for a HAR entry."""

    index: int = Field(description="Entry index for get_entry_details lookup")
    method: str
    url: str
    status: int | None = Field(description="HTTP status code, null for network errors")
    status_category: EntryStatus
    time_ms: float = Field(description="Total request time in milliseconds")
    size_bytes: int = Field(description="Response body size in bytes")
    resource_type: ResourceType


# Tool C: get_entry_details output
class TimingDetails(BaseModel):
    """Request timing breakdown."""

    blocked: float = Field(default=-1, description="Time blocked waiting (ms)")
    dns: float = Field(default=-1, description="DNS lookup time (ms)")
    connect: float = Field(default=-1, description="TCP connection time (ms)")
    ssl: float = Field(default=-1, description="SSL/TLS handshake time (ms)")
    send: float = Field(default=-1, description="Time to send request (ms)")
    wait: float = Field(default=-1, description="Time waiting for response (ms)")
    receive: float = Field(default=-1, description="Time receiving response (ms)")
    total: float = Field(description="Total request time (ms)")
    server_response_time: float = Field(
        description="Server response time: wait + receive (ms)"
    )


class EntryDetails(BaseModel):
    """Full details for a single HAR entry."""

    index: int
    url: str
    method: str
    http_version: str
    status: int | None
    status_text: str
    status_category: EntryStatus
    server_ip: str | None = Field(default=None, description="Server IP address")
    # Request
    request_headers: dict[str, str]
    request_cookies: list[dict[str, Any]]
    request_body: str | None = Field(default=None, description="Request POST data")
    query_params: list[dict[str, str]]
    # Response
    response_headers: dict[str, str]
    response_cookies: list[dict[str, Any]]
    response_body: str = Field(description="Response body (formatted if JSON)")
    response_body_truncated: bool = Field(
        description="True if body was truncated for size"
    )
    content_type: str | None
    content_size: int = Field(description="Response content size in bytes")
    # Timing
    timings: TimingDetails
    started_at: str | None = Field(default=None, description="ISO timestamp of request")


# Tool D: generate_curl_command output
class CurlCommand(BaseModel):
    """Generated cURL command for reproducing a request."""

    command: str = Field(description="The cURL command string")
    redacted_headers: list[str] = Field(
        default_factory=list, description="Headers that were redacted for security"
    )
    warning: str | None = Field(
        default=None, description="Security warning if unsafe mode used"
    )


# Tool E: extract_binary_content output
class ExtractedBinary(BaseModel):
    """Result of extracting binary content from a response."""

    file_path: str = Field(description="Path to the extracted file")
    mime_type: str
    size_bytes: int
    original_url: str
    warning: str | None = Field(
        default=None, description="Warning about temp file cleanup"
    )

"""Pytest configuration and fixtures."""

import base64
import json
from pathlib import Path

import pytest


@pytest.fixture
def sample_har_data() -> dict:
    """Provide realistic sample HAR data for testing."""
    return {
        "log": {
            "version": "1.2",
            "creator": {"name": "Chrome DevTools", "version": "120.0"},
            "pages": [
                {
                    "id": "page_1",
                    "title": "Test Page",
                    "startedDateTime": "2024-01-15T10:00:00.000Z",
                    "pageTimings": {
                        "onContentLoad": 500,
                        "onLoad": 1000,
                    },
                }
            ],
            "entries": [
                # Entry 0: Successful JSON API call (XHR)
                {
                    "pageref": "page_1",
                    "startedDateTime": "2024-01-15T10:00:00.100Z",
                    "time": 150.5,
                    "request": {
                        "method": "GET",
                        "url": "https://api.example.com/users/123",
                        "httpVersion": "HTTP/2.0",
                        "headers": [
                            {"name": "Accept", "value": "application/json"},
                            {
                                "name": "Authorization",
                                "value": "Bearer eyJhbGciOiJIUzI1NiJ9.secret",
                            },
                            {"name": "User-Agent", "value": "TestClient/1.0"},
                        ],
                        "queryString": [
                            {"name": "include", "value": "profile"},
                        ],
                        "cookies": [
                            {"name": "session", "value": "abc123"},
                        ],
                    },
                    "response": {
                        "status": 200,
                        "statusText": "OK",
                        "httpVersion": "HTTP/2.0",
                        "headers": [
                            {"name": "Content-Type", "value": "application/json"},
                            {"name": "Cache-Control", "value": "no-cache"},
                        ],
                        "cookies": [],
                        "content": {
                            "size": 156,
                            "mimeType": "application/json",
                            "text": '{"id": 123, "name": "Test User"}',
                        },
                        "bodySize": 156,
                    },
                    "serverIPAddress": "192.168.1.100",
                    "timings": {
                        "blocked": 5,
                        "dns": 10,
                        "connect": 20,
                        "ssl": 15,
                        "send": 2,
                        "wait": 80,
                        "receive": 18.5,
                    },
                },
                # Entry 1: 404 Not Found
                {
                    "pageref": "page_1",
                    "startedDateTime": "2024-01-15T10:00:00.300Z",
                    "time": 45.0,
                    "request": {
                        "method": "GET",
                        "url": "https://api.example.com/missing-resource",
                        "httpVersion": "HTTP/2.0",
                        "headers": [],
                        "queryString": [],
                        "cookies": [],
                    },
                    "response": {
                        "status": 404,
                        "statusText": "Not Found",
                        "httpVersion": "HTTP/2.0",
                        "headers": [
                            {"name": "Content-Type", "value": "application/json"},
                        ],
                        "cookies": [],
                        "content": {
                            "size": 42,
                            "mimeType": "application/json",
                            "text": '{"error": "Resource not found"}',
                        },
                        "bodySize": 42,
                    },
                    "timings": {
                        "blocked": 1,
                        "dns": -1,
                        "connect": -1,
                        "ssl": -1,
                        "send": 1,
                        "wait": 40,
                        "receive": 3,
                    },
                },
                # Entry 2: Network error (status=0)
                {
                    "pageref": "page_1",
                    "startedDateTime": "2024-01-15T10:00:00.400Z",
                    "time": 30000,
                    "request": {
                        "method": "POST",
                        "url": "https://api.example.com/timeout",
                        "httpVersion": "HTTP/2.0",
                        "headers": [
                            {"name": "Content-Type", "value": "application/json"},
                        ],
                        "queryString": [],
                        "cookies": [],
                        "postData": {
                            "mimeType": "application/json",
                            "text": '{"action": "test"}',
                        },
                    },
                    "response": {
                        "status": 0,
                        "statusText": "",
                        "httpVersion": "",
                        "headers": [],
                        "cookies": [],
                        "content": {},
                        "bodySize": -1,
                    },
                    "timings": {
                        "blocked": -1,
                        "dns": -1,
                        "connect": -1,
                        "ssl": -1,
                        "send": -1,
                        "wait": -1,
                        "receive": -1,
                    },
                },
                # Entry 3: Incomplete response (bodySize=-1)
                {
                    "pageref": "page_1",
                    "startedDateTime": "2024-01-15T10:00:00.500Z",
                    "time": 100,
                    "request": {
                        "method": "GET",
                        "url": "https://cdn.example.com/large-file.zip",
                        "httpVersion": "HTTP/2.0",
                        "headers": [],
                        "queryString": [],
                        "cookies": [],
                    },
                    "response": {
                        "status": 200,
                        "statusText": "OK",
                        "httpVersion": "HTTP/2.0",
                        "headers": [
                            {"name": "Content-Type", "value": "application/zip"},
                        ],
                        "cookies": [],
                        "content": {
                            "size": 0,
                            "mimeType": "application/zip",
                        },
                        "bodySize": -1,
                    },
                    "timings": {
                        "blocked": 0,
                        "dns": 0,
                        "connect": 0,
                        "ssl": 0,
                        "send": 1,
                        "wait": 50,
                        "receive": 49,
                    },
                },
                # Entry 4: Image with base64 content
                {
                    "pageref": "page_1",
                    "startedDateTime": "2024-01-15T10:00:00.600Z",
                    "time": 80,
                    "request": {
                        "method": "GET",
                        "url": "https://cdn.example.com/logo.png",
                        "httpVersion": "HTTP/2.0",
                        "headers": [],
                        "queryString": [],
                        "cookies": [],
                    },
                    "response": {
                        "status": 200,
                        "statusText": "OK",
                        "httpVersion": "HTTP/2.0",
                        "headers": [
                            {"name": "Content-Type", "value": "image/png"},
                        ],
                        "cookies": [],
                        "content": {
                            "size": 100,
                            "mimeType": "image/png",
                            # Simple 1x1 red PNG
                            "text": base64.b64encode(
                                bytes(
                                    [
                                        0x89,
                                        0x50,
                                        0x4E,
                                        0x47,
                                        0x0D,
                                        0x0A,
                                        0x1A,
                                        0x0A,
                                        0x00,
                                        0x00,
                                        0x00,
                                        0x0D,
                                        0x49,
                                        0x48,
                                        0x44,
                                        0x52,
                                        0x00,
                                        0x00,
                                        0x00,
                                        0x01,
                                        0x00,
                                        0x00,
                                        0x00,
                                        0x01,
                                        0x08,
                                        0x02,
                                        0x00,
                                        0x00,
                                        0x00,
                                        0x90,
                                        0x77,
                                        0x53,
                                        0xDE,
                                        0x00,
                                        0x00,
                                        0x00,
                                        0x0C,
                                        0x49,
                                        0x44,
                                        0x41,
                                        0x54,
                                        0x08,
                                        0xD7,
                                        0x63,
                                        0xF8,
                                        0xCF,
                                        0xC0,
                                        0x00,
                                        0x00,
                                        0x00,
                                        0x03,
                                        0x00,
                                        0x01,
                                        0x00,
                                        0x05,
                                        0xFE,
                                        0xD4,
                                        0xB4,
                                        0x00,
                                        0x00,
                                        0x00,
                                        0x00,
                                        0x49,
                                        0x45,
                                        0x4E,
                                        0x44,
                                        0xAE,
                                        0x42,
                                        0x60,
                                        0x82,
                                    ]
                                )
                            ).decode(),
                            "encoding": "base64",
                        },
                        "bodySize": 67,
                    },
                    "timings": {
                        "blocked": 0,
                        "dns": 0,
                        "connect": 0,
                        "ssl": 0,
                        "send": 1,
                        "wait": 30,
                        "receive": 49,
                    },
                },
                # Entry 5: CSS file
                {
                    "pageref": "page_1",
                    "startedDateTime": "2024-01-15T10:00:00.700Z",
                    "time": 50,
                    "request": {
                        "method": "GET",
                        "url": "https://cdn.example.com/styles.css",
                        "httpVersion": "HTTP/2.0",
                        "headers": [],
                        "queryString": [],
                        "cookies": [],
                    },
                    "response": {
                        "status": 200,
                        "statusText": "OK",
                        "httpVersion": "HTTP/2.0",
                        "headers": [
                            {"name": "Content-Type", "value": "text/css"},
                        ],
                        "cookies": [],
                        "content": {
                            "size": 100,
                            "mimeType": "text/css",
                            "text": "body { color: red; }",
                        },
                        "bodySize": 100,
                    },
                    "timings": {
                        "blocked": 0,
                        "dns": 0,
                        "connect": 0,
                        "ssl": 0,
                        "send": 1,
                        "wait": 20,
                        "receive": 29,
                    },
                },
                # Entry 6: JavaScript file
                {
                    "pageref": "page_1",
                    "startedDateTime": "2024-01-15T10:00:00.800Z",
                    "time": 60,
                    "request": {
                        "method": "GET",
                        "url": "https://cdn.example.com/app.js",
                        "httpVersion": "HTTP/2.0",
                        "headers": [],
                        "queryString": [],
                        "cookies": [],
                    },
                    "response": {
                        "status": 200,
                        "statusText": "OK",
                        "httpVersion": "HTTP/2.0",
                        "headers": [
                            {"name": "Content-Type", "value": "application/javascript"},
                        ],
                        "cookies": [],
                        "content": {
                            "size": 200,
                            "mimeType": "application/javascript",
                            "text": "console.log('Hello');",
                        },
                        "bodySize": 200,
                    },
                    "timings": {
                        "blocked": 0,
                        "dns": 0,
                        "connect": 0,
                        "ssl": 0,
                        "send": 1,
                        "wait": 25,
                        "receive": 34,
                    },
                },
                # Entry 7: 500 Server Error
                {
                    "pageref": "page_1",
                    "startedDateTime": "2024-01-15T10:00:00.900Z",
                    "time": 200,
                    "request": {
                        "method": "POST",
                        "url": "https://api.example.com/error-endpoint",
                        "httpVersion": "HTTP/2.0",
                        "headers": [
                            {"name": "Content-Type", "value": "application/json"},
                        ],
                        "queryString": [],
                        "cookies": [],
                        "postData": {
                            "mimeType": "application/json",
                            "text": '{"trigger": "error"}',
                        },
                    },
                    "response": {
                        "status": 500,
                        "statusText": "Internal Server Error",
                        "httpVersion": "HTTP/2.0",
                        "headers": [
                            {"name": "Content-Type", "value": "application/json"},
                        ],
                        "cookies": [],
                        "content": {
                            "size": 50,
                            "mimeType": "application/json",
                            "text": '{"error": "Internal server error"}',
                        },
                        "bodySize": 50,
                    },
                    "timings": {
                        "blocked": 0,
                        "dns": 0,
                        "connect": 0,
                        "ssl": 0,
                        "send": 1,
                        "wait": 180,
                        "receive": 19,
                    },
                },
            ],
        }
    }


@pytest.fixture
def har_file(tmp_path: Path, sample_har_data: dict) -> Path:
    """Write sample HAR to a temp file and return path."""
    har_path = tmp_path / "test.har"
    har_path.write_text(json.dumps(sample_har_data))
    return har_path


@pytest.fixture
def empty_har_file(tmp_path: Path) -> Path:
    """Create a HAR file with no entries."""
    har_path = tmp_path / "empty.har"
    har_path.write_text(
        json.dumps(
            {
                "log": {
                    "version": "1.2",
                    "creator": {"name": "test", "version": "1.0"},
                    "pages": [],
                    "entries": [],
                }
            }
        )
    )
    return har_path

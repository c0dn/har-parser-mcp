"""Tool E: extract_binary_content - Decode and save binary responses."""

import base64
import contextlib
import mimetypes
import tempfile
from pathlib import Path

from har_parser_mcp.models import ExtractedBinary
from har_parser_mcp.utils.parsing import get_entry_by_index


def extract_binary_content(file_path: str, entry_index: int) -> ExtractedBinary:
    """Decode base64 binary response and save to a temp file.

    Extracts binary content (images, PDFs, etc.) from HAR responses
    that are encoded in base64 format.

    Args:
        file_path: Path to the .har file
        entry_index: Zero-based index of the entry

    Returns:
        ExtractedBinary with file path and metadata

    Raises:
        FileNotFoundError: If the file doesn't exist
        IndexError: If the entry index is out of bounds
        ValueError: If the response is not base64 encoded or has no content
    """
    entry = get_entry_by_index(file_path, entry_index)
    response = entry.response

    # Get content info
    content: dict[str, str] = {}
    with contextlib.suppress(AttributeError, KeyError):
        content = response.get("content", {}) or {}

    if not content:
        raise ValueError(f"Entry {entry_index} has no response content")

    # Check encoding
    encoding = content.get("encoding", "")
    if encoding.lower() != "base64":
        raise ValueError(
            f"Entry {entry_index} is not base64 encoded. Encoding: {encoding or 'none'}"
        )

    # Get the text (base64 data)
    text = content.get("text", "")
    if not text:
        raise ValueError(f"Entry {entry_index} has no content text")

    # Decode base64
    try:
        binary_data = base64.b64decode(text)
    except Exception as e:
        raise ValueError(f"Failed to decode base64 content: {e}") from e

    # Get MIME type and determine extension
    mime_type = content.get("mimeType", "application/octet-stream")

    # Guess extension from MIME type
    extension = mimetypes.guess_extension(mime_type.split(";")[0].strip())
    if not extension:
        extension = ".bin"

    # Create temp file
    temp_dir = Path(tempfile.gettempdir())
    prefix = f"har_extract_{entry_index}_"

    with tempfile.NamedTemporaryFile(
        mode="wb",
        suffix=extension,
        prefix=prefix,
        dir=temp_dir,
        delete=False,
    ) as f:
        f.write(binary_data)
        output_path = f.name

    return ExtractedBinary(
        file_path=output_path,
        mime_type=mime_type,
        size_bytes=len(binary_data),
        original_url=entry.url or "",
        warning=(
            "This file is saved in the system temp directory. "
            "It will be cleaned up on system restart or may be deleted by "
            "temp file cleanup."
        ),
    )

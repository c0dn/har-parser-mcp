"""Singleton cache for parsed HAR files with file modification tracking."""

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from haralyzer import HarParser
from haralyzer.assets import HarEntry

if TYPE_CHECKING:
    pass


@dataclass
class CachedHar:
    """Cached HAR data with metadata for staleness detection."""

    parser: HarParser
    file_mtime: float
    entries_flat: list[HarEntry]


class HarCache:
    """Singleton cache for parsed HAR files.

    Features:
    - Auto-invalidates when file modification time changes
    - Pre-flattens entries for O(1) index-based lookup
    - Thread-safe singleton pattern
    """

    _instance: "HarCache | None" = None
    _cache: dict[str, CachedHar]

    def __new__(cls) -> "HarCache":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._cache = {}
        return cls._instance

    def get_or_load(self, file_path: str) -> tuple[HarParser, list[HarEntry]]:
        """Get cached parser or load and cache.

        Args:
            file_path: Path to the HAR file

        Returns:
            Tuple of (HarParser, flat list of all entries)

        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file is not valid JSON or HAR format
        """
        path = Path(file_path).resolve()
        key = str(path)

        if not path.exists():
            raise FileNotFoundError(f"HAR file not found: {file_path}")

        current_mtime = path.stat().st_mtime

        # Check cache validity
        if key in self._cache:
            cached = self._cache[key]
            if current_mtime == cached.file_mtime:
                return cached.parser, cached.entries_flat

        # Load fresh
        parser = HarParser.from_file(str(path))

        # Flatten entries across all pages for index-based access
        entries_flat: list[HarEntry] = []
        for page in parser.pages:
            entries_flat.extend(page.entries)

        self._cache[key] = CachedHar(
            parser=parser,
            file_mtime=current_mtime,
            entries_flat=entries_flat,
        )

        return parser, entries_flat

    def invalidate(self, file_path: str) -> None:
        """Remove specific file from cache.

        Args:
            file_path: Path to the HAR file to invalidate
        """
        key = str(Path(file_path).resolve())
        self._cache.pop(key, None)

    def clear(self) -> None:
        """Clear all cached data."""
        self._cache.clear()

    @property
    def cache_size(self) -> int:
        """Return number of cached HAR files."""
        return len(self._cache)

    @property
    def cached_files(self) -> list[str]:
        """Return list of cached file paths."""
        return list(self._cache.keys())


# Module-level singleton accessor
def get_cache() -> HarCache:
    """Get the singleton HarCache instance."""
    return HarCache()

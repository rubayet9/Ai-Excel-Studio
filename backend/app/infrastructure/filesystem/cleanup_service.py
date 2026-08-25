"""
AI Excel Studio — Temporary Files & Cache Cleanup Service.

Prunes stale temporary render, OCR, and conversion files based on TTL.
Never deletes user-owned project or source files.
"""

import contextlib
import time
from pathlib import Path

from app.core.logging import get_logger
from app.infrastructure.filesystem.path_service import PathService

logger = get_logger(__name__)


class CleanupService:
    """Service for safely pruning temporary files and expired cache artifacts."""

    @staticmethod
    def cleanup_directory(
        dir_path: Path,
        max_age_seconds: int = 86400,  # 24 hours default TTL
    ) -> int:
        """
        Delete files in dir_path older than max_age_seconds.

        Returns:
            int: Number of deleted files.
        """
        if not dir_path.exists():
            return 0

        deleted_count = 0
        now = time.time()
        cutoff = now - max_age_seconds

        for item in dir_path.rglob("*"):
            if item.is_file():
                try:
                    mtime = item.stat().st_mtime
                    if mtime < cutoff:
                        item.unlink(missing_ok=True)
                        deleted_count += 1
                except Exception as exc:
                    logger.warning(
                        "Failed to clean temp file",
                        path=str(item),
                        error=str(exc),
                    )

        # Remove empty subdirectories
        for item in sorted(dir_path.rglob("*"), key=lambda p: len(p.parts), reverse=True):
            if item.is_dir() and not any(item.iterdir()):
                with contextlib.suppress(Exception):
                    item.rmdir()

        return deleted_count

    @classmethod
    def cleanup_temp(cls, max_age_seconds: int = 86400) -> int:
        """Clean global temporary directory."""
        temp_dir = PathService.get_temp_dir()
        count = cls.cleanup_directory(temp_dir, max_age_seconds)
        if count > 0:
            logger.info("Cleaned stale temporary files", count=count, dir=str(temp_dir))
        return count

    @classmethod
    def cleanup_cache(cls, max_age_seconds: int = 604800) -> int:  # 7 days
        """Clean global cache directory."""
        cache_dir = PathService.get_cache_dir()
        count = cls.cleanup_directory(cache_dir, max_age_seconds)
        if count > 0:
            logger.info("Cleaned stale cache files", count=count, dir=str(cache_dir))
        return count

    @classmethod
    def run_startup_cleanup(cls) -> None:
        """Execute non-destructive cleanup of temporary files on application startup."""
        try:
            temp_count = cls.cleanup_temp(max_age_seconds=3600)  # 1 hour on startup
            cache_count = cls.cleanup_cache(max_age_seconds=604800)
            logger.info(
                "Startup cleanup completed",
                temp_files_removed=temp_count,
                cache_files_removed=cache_count,
            )
        except Exception as exc:
            logger.error("Startup cleanup encountered an error", error=str(exc))

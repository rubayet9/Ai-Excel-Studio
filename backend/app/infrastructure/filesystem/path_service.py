"""
AI Excel Studio — Path Security & Directory Resolution Service.

Ensures strict path confinement within permitted workspace directories.
Rejects path traversal attempts (`../`, escaping absolute paths, symlink attacks).
"""

from pathlib import Path

from app.core.config import settings
from app.core.exceptions import PathTraversalError


class PathService:
    """Service for resolving, validating, and managing workspace paths securely."""

    @staticmethod
    def resolve_safe_path(base_dir: Path | str, user_path: Path | str) -> Path:
        """
        Resolve user-provided path relative to base_dir and ensure it does not escape base_dir.

        Raises:
            PathTraversalError: If the resolved path lies outside the base directory.
        """
        base = Path(base_dir).resolve()
        target = (base / user_path).resolve()

        try:
            # target.relative_to(base) raises ValueError if target is not within base
            target.relative_to(base)
        except ValueError as err:
            raise PathTraversalError() from err

        return target

    @classmethod
    def get_project_root(cls, project_uuid: str) -> Path:
        """Get the root storage directory for a specific project."""
        project_dir = cls.resolve_safe_path(settings.projects_dir, project_uuid)
        project_dir.mkdir(parents=True, exist_ok=True)
        return project_dir

    @classmethod
    def get_project_uploads_dir(cls, project_uuid: str) -> Path:
        """Get directory for original, immutable user uploads."""
        uploads_dir = cls.get_project_root(project_uuid) / "uploads"
        uploads_dir.mkdir(parents=True, exist_ok=True)
        return uploads_dir

    @classmethod
    def get_project_working_dir(cls, project_uuid: str) -> Path:
        """Get directory for working copies and intermediate transformations."""
        working_dir = cls.get_project_root(project_uuid) / "working"
        working_dir.mkdir(parents=True, exist_ok=True)
        return working_dir

    @classmethod
    def get_project_exports_dir(cls, project_uuid: str) -> Path:
        """Get directory for finished export artifacts."""
        exports_dir = cls.get_project_root(project_uuid) / "exports"
        exports_dir.mkdir(parents=True, exist_ok=True)
        return exports_dir

    @classmethod
    def get_temp_dir(cls) -> Path:
        """Get global application temporary directory."""
        temp_dir = settings.temp_dir.resolve()
        temp_dir.mkdir(parents=True, exist_ok=True)
        return temp_dir

    @classmethod
    def get_cache_dir(cls) -> Path:
        """Get global application cache directory."""
        cache_dir = settings.cache_dir.resolve()
        cache_dir.mkdir(parents=True, exist_ok=True)
        return cache_dir

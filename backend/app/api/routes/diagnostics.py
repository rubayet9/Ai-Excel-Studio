"""
AI Excel Studio — System Diagnostics & Security Health API Routes.

Provides comprehensive system diagnostics, runtime verification, storage status,
and tool registry security inspection.
"""

from __future__ import annotations

import platform
import shutil
import sys
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session
from app.core.config import settings
from app.core.constants import APP_NAME, APP_VERSION
from app.tools.registry import ToolRegistry

router = APIRouter()


@router.get("/diagnostics/system-health", status_code=status.HTTP_200_OK)
async def get_system_health(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, Any]:
    """
    Perform full system diagnostics covering database, filesystem,
    runtime environment, and tool security permissions.
    """
    # 1. Database Health Check
    db_status = "healthy"
    db_error = None
    try:
        result = await session.execute(text("SELECT 1"))
        _ = result.scalar()
    except Exception as exc:
        db_status = "unhealthy"
        db_error = str(exc)

    # 2. Filesystem & Storage Check
    data_dir = settings.DATA_DIR
    data_dir_exists = data_dir.exists()
    disk_total, disk_used, disk_free = shutil.disk_usage(data_dir.parent if data_dir.parent.exists() else Path.cwd())

    # 3. Tool Registry Security Inspection
    registry = ToolRegistry()
    if not registry.list_tools():
        from app.tools.cleaning_tools import register_cleaning_tools
        from app.tools.excel_tools import register_excel_tools
        from app.tools.export_tools import register_export_tools
        from app.tools.ingestion_tools import register_ingestion_tools
        from app.tools.places_tools import register_places_tools
        from app.tools.template_tools import register_template_tools

        register_excel_tools(registry)
        register_ingestion_tools(registry)
        register_cleaning_tools(registry)
        register_places_tools(registry)
        register_template_tools(registry)
        register_export_tools(registry)

    all_tools = registry.list_tools()
    permission_breakdown: dict[str, int] = {}
    for t in all_tools:
        perm_name = t.permission.value if hasattr(t.permission, "value") else str(t.permission)
        permission_breakdown[perm_name] = permission_breakdown.get(perm_name, 0) + 1

    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "app": {
            "name": APP_NAME,
            "version": APP_VERSION,
            "env": settings.APP_ENV,
        },
        "database": {
            "status": db_status,
            "url_driver": settings.DATABASE_URL.split("://")[0] if "://" in settings.DATABASE_URL else "sqlite",
            "error": db_error,
        },
        "storage": {
            "data_directory": str(data_dir),
            "exists": data_dir_exists,
            "disk_free_gb": round(disk_free / (1024 ** 3), 2),
            "disk_total_gb": round(disk_total / (1024 ** 3), 2),
        },
        "runtime": {
            "python_version": sys.version.split()[0],
            "platform": platform.platform(),
            "os_name": platform.system(),
            "architecture": platform.machine(),
        },
        "tool_security": {
            "total_registered_tools": len(all_tools),
            "permission_breakdown": permission_breakdown,
            "arbitrary_execution_allowed": False,
        },
    }

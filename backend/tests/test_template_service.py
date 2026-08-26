"""
AI Excel Studio — Unit Tests for Template Service & Workbook Generators.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from app.application.services.excel_service import ExcelService
from app.application.services.template_service import TEMPLATES_CATALOG, TemplateService
from app.core.exceptions import AppError


def test_list_templates() -> None:
    templates = TemplateService.list_templates()
    assert len(templates) == 6
    ids = [t["id"] for t in templates]
    assert "financial_pnl" in ids
    assert "sales_invoice" in ids
    assert "lead_tracker" in ids
    assert "project_gantt_planner" in ids
    assert "inventory_stock_manager" in ids
    assert "monthly_budget_tracker" in ids


def test_get_template_detail() -> None:
    t = TemplateService.get_template("financial_pnl")
    assert t["name"] == "Profit & Loss (P&L) Statement"
    assert t["category"] == "Finance"
    assert len(t["key_formulas"]) > 0

    with pytest.raises(AppError) as exc_info:
        TemplateService.get_template("nonexistent_template_xyz")
    assert exc_info.value.status_code == 404


@pytest.mark.parametrize("meta", TEMPLATES_CATALOG)
def test_instantiate_all_templates(tmp_path: Path, meta: Any) -> None:
    target_file = tmp_path / f"{meta.id}.xlsx"
    saved_path = TemplateService.instantiate_template(meta.id, target_file)
    assert saved_path.exists()
    assert saved_path.stat().st_size > 0

    # Validate workbook with ExcelService
    wb = ExcelService.open_workbook(saved_path)
    assert meta.sheet_name in wb.sheetnames
    ws = wb[meta.sheet_name]

    # Verify title cell is populated
    assert ws["A1"].value is not None
    assert str(ws["A1"].value).strip() != ""

    # Verify at least one formula exists in the worksheet
    has_formula = False
    for row in ws.iter_rows(values_only=False):
        for cell in row:
            if cell.value and str(cell.value).startswith("="):
                has_formula = True
                break
        if has_formula:
            break

    assert has_formula, f"Template '{meta.id}' should contain formula definitions"
    wb.close()

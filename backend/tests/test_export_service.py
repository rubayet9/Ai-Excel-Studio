"""
AI Excel Studio — Unit Tests for Export Service.
"""

from __future__ import annotations

import json
from pathlib import Path

import openpyxl
import pytest

from app.application.services.export_service import ExportService


@pytest.fixture
def sample_workbook(tmp_path: Path) -> Path:
    wb_path = tmp_path / "sample_sales.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "SalesData"
    ws.append(["Region", "Representative", "Revenue", "Units"])
    ws.append(["North", "Alice", 15000, 120])
    ws.append(["South", "Bob", 22000, 180])
    ws.append(["East", "Charlie", 18500, 150])
    ws.append(["West", "Diana", 31000, 240])
    wb.save(wb_path)
    wb.close()
    return wb_path


def test_export_sheet_to_csv(sample_workbook: Path, tmp_path: Path) -> None:
    target = tmp_path / "sales.csv"
    out = ExportService.export_sheet_to_csv(sample_workbook, "SalesData", target)
    assert out.exists()
    content = out.read_text(encoding="utf-8")
    assert "Region,Representative,Revenue,Units" in content
    assert "Alice" in content
    assert "31000" in content


def test_export_sheet_to_tsv(sample_workbook: Path, tmp_path: Path) -> None:
    target = tmp_path / "sales.tsv"
    out = ExportService.export_sheet_to_csv(sample_workbook, "SalesData", target, delimiter="\t")
    assert out.exists()
    content = out.read_text(encoding="utf-8")
    assert "Region\tRepresentative\tRevenue\tUnits" in content


def test_export_sheet_to_json(sample_workbook: Path, tmp_path: Path) -> None:
    target = tmp_path / "sales.json"
    out = ExportService.export_sheet_to_json(sample_workbook, "SalesData", target)
    assert out.exists()
    data = json.loads(out.read_text(encoding="utf-8"))
    assert isinstance(data, list)
    assert len(data) == 4
    assert data[0]["Representative"] == "Alice"
    assert data[3]["Revenue"] == 31000


def test_export_sheet_to_html(sample_workbook: Path, tmp_path: Path) -> None:
    target = tmp_path / "sales.html"
    out = ExportService.export_sheet_to_html(sample_workbook, "SalesData", target, title="Sales Performance Report")
    assert out.exists()
    html = out.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in html
    assert "Sales Performance Report" in html
    assert "Alice" in html
    assert "excel-table" in html


def test_export_sheet_to_pdf(sample_workbook: Path, tmp_path: Path) -> None:
    target = tmp_path / "sales.pdf"
    out = ExportService.export_sheet_to_pdf(sample_workbook, "SalesData", target, title="Executive Summary")
    assert out.exists()
    assert out.stat().st_size > 1000
    # PDF magic header
    with open(out, "rb") as f:
        header = f.read(4)
        assert header == b"%PDF"


def test_export_dispatcher_all_formats(sample_workbook: Path, tmp_path: Path) -> None:
    for fmt in ["xlsx", "csv", "tsv", "json", "html", "pdf"]:
        target = tmp_path / f"out.{fmt}"
        out = ExportService.export_workbook(
            file_path=sample_workbook,
            export_format=fmt,
            target_path=target,
            sheet_name="SalesData",
        )
        assert out.exists()
        assert out.stat().st_size > 0

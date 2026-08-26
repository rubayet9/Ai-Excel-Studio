"""
AI Excel Studio — PDF Ingestion Service Unit Tests.

Tests table extraction, multi-page parsing, data casting, and workbook generation from PDFs.
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pypdf
import pytest

from app.application.services.excel_service import ExcelService
from app.application.services.pdf_ingestion_service import PDFIngestionService
from app.core.exceptions import AppError


def create_blank_pdf(file_path: Path, num_pages: int = 1) -> Path:
    """Helper to create a valid minimal PDF file for testing."""
    writer = pypdf.PdfWriter()
    for _ in range(num_pages):
        writer.add_blank_page(width=400, height=600)
    with open(file_path, "wb") as f:
        writer.write(f)
    return file_path


class TestPDFIngestion:
    """Tests for PDFIngestionService."""

    def test_nonexistent_pdf_raises_error(self, tmp_path: Path) -> None:
        fake_path = tmp_path / "nonexistent.pdf"
        with pytest.raises(AppError) as exc:
            PDFIngestionService.extract_tables_from_pdf(fake_path)
        assert exc.value.error_code == "FILE_NOT_FOUND"

    def test_blank_pdf_returns_empty_list(self, tmp_path: Path) -> None:
        pdf_path = create_blank_pdf(tmp_path / "blank.pdf", num_pages=2)
        tables = PDFIngestionService.extract_tables_from_pdf(pdf_path)
        assert isinstance(tables, list)
        assert len(tables) == 0

    def test_cast_value_types(self) -> None:
        assert PDFIngestionService._cast_value("100") == 100
        assert PDFIngestionService._cast_value("-42") == -42
        assert PDFIngestionService._cast_value("$1,250.50") == 1250.50
        assert PDFIngestionService._cast_value("99.9%") == 99.9
        assert PDFIngestionService._cast_value("Engineering Team") == "Engineering Team"
        assert PDFIngestionService._cast_value(None) is None
        assert PDFIngestionService._cast_value("") is None

    def test_extract_mocked_pdf_tables(self, tmp_path: Path) -> None:
        pdf_path = create_blank_pdf(tmp_path / "sample.pdf")

        mock_page = MagicMock()
        mock_page.extract_tables.return_value = [
            [
                ["Product", "Quantity", "Price", "Total"],
                ["Widget A", "10", "$50.00", "$500.00"],
                ["Widget B", "5", "$120.00", "$600.00"],
            ]
        ]

        with patch("pdfplumber.open") as mock_open:
            mock_pdf = MagicMock()
            mock_pdf.pages = [mock_page]
            mock_open.return_value.__enter__.return_value = mock_pdf

            tables = PDFIngestionService.extract_tables_from_pdf(pdf_path)
            assert len(tables) == 1
            assert tables[0]["headers"] == ["Product", "Quantity", "Price", "Total"]
            assert tables[0]["row_count"] == 2
            assert tables[0]["rows"][0] == ["Widget A", 10, 50.0, 500.0]

    def test_pdf_to_workbook_generation(self, tmp_path: Path) -> None:
        pdf_path = create_blank_pdf(tmp_path / "report.pdf")
        out_xlsx = tmp_path / "converted_report.xlsx"

        mock_page = MagicMock()
        mock_page.extract_tables.return_value = [
            [
                ["Department", "Headcount", "Budget"],
                ["Engineering", "25", "2500000"],
                ["Sales", "40", "3200000"],
            ]
        ]

        with patch("pdfplumber.open") as mock_open:
            mock_pdf = MagicMock()
            mock_pdf.pages = [mock_page]
            mock_open.return_value.__enter__.return_value = mock_pdf

            result_path = PDFIngestionService.pdf_to_workbook(pdf_path, out_xlsx)
            assert result_path.exists()

            # Verify openable with ExcelService
            wb = ExcelService.open_workbook(result_path)
            sheet_name = wb.sheetnames[0]
            assert "Page_1" in sheet_name
            ws = wb[sheet_name]
            assert ws.cell(1, 1).value == "Department"
            assert ws.cell(2, 2).value == 25
            wb.close()

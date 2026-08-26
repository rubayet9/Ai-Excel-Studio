"""
AI Excel Studio — PDF Ingestion Service.

Extracts structured tables from digital and scanned PDF files using pdfplumber,
handles multi-page documents, detects headers, infers data types, and writes to Excel workbooks.
"""

from pathlib import Path
from typing import Any

import pdfplumber

from app.application.services.excel_service import ExcelService
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.domain.excel_enums import HeaderStyle

logger = get_logger(__name__)


class PDFIngestionService:
    """Service for extracting tabular data from PDF documents."""

    @staticmethod
    def extract_tables_from_pdf(
        pdf_path: str | Path,
        pages: list[int] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Extract tables from a PDF file.

        Args:
            pdf_path: Path to the PDF file on disk.
            pages: Optional list of 1-indexed page numbers to extract. If None, extracts all pages.

        Returns:
            List of extracted table dictionaries with page_number, table_index, headers, and rows.
        """
        path = Path(pdf_path)
        if not path.exists():
            raise AppError(f"PDF file not found: {path}", error_code="FILE_NOT_FOUND", status_code=404)

        extracted_tables: list[dict[str, Any]] = []

        try:
            with pdfplumber.open(path) as pdf:
                total_pages = len(pdf.pages)
                page_indices = (
                    [p - 1 for p in pages if 1 <= p <= total_pages]
                    if pages
                    else list(range(total_pages))
                )

                for page_idx in page_indices:
                    page = pdf.pages[page_idx]
                    page_num = page_idx + 1

                    raw_tables = page.extract_tables()
                    for t_idx, raw_table in enumerate(raw_tables):
                        if not raw_table or len(raw_table) == 0:
                            continue

                        # Clean cell values
                        cleaned_table = [
                            [
                                (cell.strip() if isinstance(cell, str) else cell)
                                for cell in row
                            ]
                            for row in raw_table
                            if any(cell is not None and str(cell).strip() != "" for cell in row)
                        ]

                        if not cleaned_table:
                            continue

                        # Treat first row as headers
                        raw_headers = cleaned_table[0]
                        headers = [
                            str(h).strip() if (h is not None and str(h).strip() != "") else f"Col_{c + 1}"
                            for c, h in enumerate(raw_headers)
                        ]

                        rows = cleaned_table[1:]

                        # Infer types and parse numbers
                        typed_rows = []
                        for row in rows:
                            padded_row = list(row) + [None] * max(0, len(headers) - len(row))
                            typed_row = [PDFIngestionService._cast_value(val) for val in padded_row[: len(headers)]]
                            typed_rows.append(typed_row)

                        extracted_tables.append({
                            "page_number": page_num,
                            "table_index": t_idx + 1,
                            "headers": headers,
                            "rows": typed_rows,
                            "row_count": len(typed_rows),
                            "col_count": len(headers),
                        })

            logger.info(
                "Extracted PDF tables",
                pdf_path=str(path),
                tables_found=len(extracted_tables),
            )
            return extracted_tables
        except AppError:
            raise
        except Exception as exc:
            logger.error("Failed to extract tables from PDF", path=str(path), error=str(exc))
            raise AppError(
                f"Failed to process PDF: {exc}",
                error_code="PDF_PROCESSING_ERROR",
                details={"path": str(path), "error": str(exc)},
            ) from exc

    @staticmethod
    def pdf_to_workbook(
        pdf_path: str | Path,
        output_path: str | Path,
        sheet_prefix: str = "Page",
    ) -> Path:
        """
        Extract all tables from a PDF and save them into a new Excel workbook.

        Each page/table is written to a dedicated sheet with professional formatting.
        """
        import openpyxl

        extracted = PDFIngestionService.extract_tables_from_pdf(pdf_path)
        out_path = Path(output_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        if not extracted:
            return ExcelService.create_workbook(out_path, ["Extracted Data"])

        wb = openpyxl.Workbook()
        # Remove default sheet
        wb.remove(wb.active)

        seen_names: set[str] = set()
        for _idx, table in enumerate(extracted):
            candidate_name = f"{sheet_prefix}_{table['page_number']}"
            if len(extracted) > 1 and table["table_index"] > 1:
                candidate_name += f"_T{table['table_index']}"
            candidate_name = candidate_name[:31]

            final_name = candidate_name
            c = 1
            while final_name in seen_names:
                final_name = f"{candidate_name[:28]}_{c}"
                c += 1
            seen_names.add(final_name)

            ws = wb.create_sheet(title=final_name)

            # Write headers
            for col_idx, header in enumerate(table["headers"], start=1):
                ws.cell(row=1, column=col_idx, value=header)

            # Write rows
            for r_idx, row_data in enumerate(table["rows"], start=2):
                for col_idx, val in enumerate(row_data, start=1):
                    ws.cell(row=r_idx, column=col_idx, value=val)

            ExcelService.apply_header_style(wb, final_name, HeaderStyle.BLUE_FILL)
            ExcelService.auto_fit_columns(wb, final_name)

        ExcelService.save_workbook(wb, out_path)
        wb.close()

        logger.info(
            "Created workbook from PDF",
            pdf_path=str(pdf_path),
            output_path=str(out_path),
            sheets=len(seen_names),
        )
        return out_path

    @staticmethod
    def _cast_value(val: Any) -> Any:
        """Helper to cast string numbers or currency to float/int."""
        if val is None:
            return None
        if isinstance(val, (int, float, bool)):
            return val

        s = str(val).strip()
        if not s:
            return None

        # Clean currency/percentage symbols for numeric check
        clean_s = s.replace("$", "").replace(",", "").replace("%", "").strip()

        # Check integer
        if clean_s.isdigit() or (clean_s.startswith("-") and clean_s[1:].isdigit()):
            try:
                return int(clean_s)
            except ValueError:
                pass

        # Check float
        try:
            if "." in clean_s:
                return float(clean_s)
        except ValueError:
            pass

        return s

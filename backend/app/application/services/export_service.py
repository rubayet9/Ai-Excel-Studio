"""
AI Excel Studio — Export Service.

Converts Excel workbooks and sheets into multiple formats (CSV, TSV, JSON, HTML, PDF)
with proper styling, encoding, and deterministic output files.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.application.services.excel_service import ExcelService
from app.application.services.pandas_service import PandasService
from app.core.exceptions import AppError
from app.core.logging import get_logger

logger = get_logger(__name__)


class ExportService:
    """Multi-format spreadsheet export engine."""

    @classmethod
    def export_sheet_to_csv(
        cls,
        file_path: Path,
        sheet_name: str,
        target_path: Path,
        delimiter: str = ",",
        encoding: str = "utf-8",
    ) -> Path:
        """Export a sheet to CSV or TSV format."""
        target_path.parent.mkdir(parents=True, exist_ok=True)
        df = PandasService.read_sheet(file_path, sheet_name=sheet_name)
        df.to_csv(target_path, sep=delimiter, index=False, encoding=encoding)
        logger.info("Exported sheet to CSV", sheet=sheet_name, path=str(target_path))
        return target_path

    @classmethod
    def export_sheet_to_json(
        cls,
        file_path: Path,
        sheet_name: str,
        target_path: Path,
        orient: str = "records",
        indent: int = 2,
    ) -> Path:
        """Export a sheet to formatted JSON format."""
        target_path.parent.mkdir(parents=True, exist_ok=True)
        df = PandasService.read_sheet(file_path, sheet_name=sheet_name)

        # Clean NaN/None values for standard JSON
        clean_dict = json.loads(df.to_json(orient=orient, date_format="iso"))
        target_path.write_text(json.dumps(clean_dict, indent=indent), encoding="utf-8")
        logger.info("Exported sheet to JSON", sheet=sheet_name, path=str(target_path))
        return target_path

    @classmethod
    def export_sheet_to_html(
        cls,
        file_path: Path,
        sheet_name: str,
        target_path: Path,
        title: str | None = None,
    ) -> Path:
        """Export a sheet to a responsive standalone interactive HTML report."""
        target_path.parent.mkdir(parents=True, exist_ok=True)
        df = PandasService.read_sheet(file_path, sheet_name=sheet_name)

        doc_title = title or f"{file_path.stem} — {sheet_name}"
        table_html = df.to_html(
            classes="excel-table",
            index=False,
            na_rep="—",
            border=0,
            escape=True,
        )

        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{doc_title}</title>
  <style>
    :root {{
      --primary: #1F4E79;
      --surface: #ffffff;
      --bg: #f8fafc;
      --border: #e2e8f0;
      --text: #0f172a;
      --text-muted: #64748b;
    }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
      background-color: var(--bg);
      color: var(--text);
      margin: 0;
      padding: 32px 24px;
    }}
    .container {{
      max-width: 1200px;
      margin: 0 auto;
      background: var(--surface);
      border-radius: 12px;
      box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
      padding: 24px 32px;
      border: 1px solid var(--border);
    }}
    header {{
      margin-bottom: 24px;
      border-bottom: 2px solid var(--primary);
      padding-bottom: 12px;
    }}
    h1 {{
      font-size: 20px;
      font-weight: 700;
      color: var(--primary);
      margin: 0 0 4px 0;
    }}
    .meta {{
      font-size: 12px;
      color: var(--text-muted);
    }}
    .table-wrapper {{
      overflow-x: auto;
      border-radius: 8px;
      border: 1px solid var(--border);
    }}
    table.excel-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
      text-align: left;
    }}
    table.excel-table th {{
      background-color: var(--primary);
      color: #ffffff;
      font-weight: 600;
      padding: 10px 14px;
      white-space: nowrap;
    }}
    table.excel-table td {{
      padding: 8px 14px;
      border-bottom: 1px solid var(--border);
      white-space: nowrap;
    }}
    table.excel-table tr:nth-child(even) td {{
      background-color: #f8fafc;
    }}
    table.excel-table tr:hover td {{
      background-color: #f1f5f9;
    }}
    footer {{
      margin-top: 24px;
      text-align: right;
      font-size: 11px;
      color: var(--text-muted);
    }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>{doc_title}</h1>
      <div class="meta">Exported from AI Excel Studio • Sheet: {sheet_name} • Total Rows: {len(df)}</div>
    </header>
    <div class="table-wrapper">
      {table_html}
    </div>
    <footer>
      Generated with AI Excel Studio Enterprise Report Engine
    </footer>
  </div>
</body>
</html>"""

        target_path.write_text(html_content, encoding="utf-8")
        logger.info("Exported sheet to HTML", sheet=sheet_name, path=str(target_path))
        return target_path

    @classmethod
    def export_sheet_to_pdf(
        cls,
        file_path: Path,
        sheet_name: str,
        target_path: Path,
        title: str | None = None,
    ) -> Path:
        """
        Export a sheet to a styled PDF document using ReportLab.
        Uses landscape letter orientation, Navy blue table headers, alternating row colors,
        and auto-wrapped paragraphs.
        """
        target_path.parent.mkdir(parents=True, exist_ok=True)
        df = PandasService.read_sheet(file_path, sheet_name=sheet_name)

        # Setup document layout
        doc = SimpleDocTemplate(
            str(target_path),
            pagesize=landscape(letter),
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            name="ReportTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=colors.HexColor("#1F4E79"),
        )
        subtitle_style = ParagraphStyle(
            name="ReportSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#595959"),
        )
        cell_style = ParagraphStyle(
            name="TableCell",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=colors.black,
        )
        header_cell_style = ParagraphStyle(
            name="TableHeaderCell",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11,
            textColor=colors.white,
        )

        elements: list[Any] = []

        # Title and Subtitle Block
        doc_title = title or f"{file_path.stem} — {sheet_name}"
        elements.append(Paragraph(doc_title, title_style))
        elements.append(Paragraph(f"Sheet: {sheet_name}  |  Total Rows: {len(df)}  |  AI Excel Studio Report", subtitle_style))
        elements.append(Spacer(1, 14))

        # Build table data
        headers = [str(col) for col in df.columns]
        if not headers:
            headers = ["Status"]
            table_data = [
                [Paragraph("Status", header_cell_style)],
                [Paragraph("Worksheet contains no tabular data.", cell_style)],
            ]
        else:
            table_data = [[Paragraph(h, header_cell_style) for h in headers]]
            for _, row in df.iterrows():
                row_cells = []
                for val in row:
                    if pd.isna(val):
                        display_val = "—"
                    elif isinstance(val, (int, float)):
                        display_val = f"{val:,.2f}" if isinstance(val, float) else f"{val:,}"
                    else:
                        display_val = str(val)
                    row_cells.append(Paragraph(display_val, cell_style))
                table_data.append(row_cells)

        # Style table
        num_cols = len(headers)
        col_width = (792 - 72) / max(num_cols, 1)  # Landscape letter width: 792pt - 72pt margins

        pdf_table = Table(table_data, colWidths=[col_width] * num_cols, repeatRows=1)
        pdf_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ])
        )

        elements.append(pdf_table)
        doc.build(elements)
        logger.info("Exported sheet to PDF", sheet=sheet_name, path=str(target_path))
        return target_path

    @classmethod
    def export_workbook(
        cls,
        file_path: Path,
        export_format: str,
        target_path: Path,
        sheet_name: str | None = None,
        title: str | None = None,
    ) -> Path:
        """
        Unified dispatcher for exporting workbooks or sheets to any supported format.
        Supported formats: 'xlsx', 'csv', 'tsv', 'json', 'html', 'pdf'.
        """
        fmt = export_format.lower().strip().lstrip(".")
        target_path.parent.mkdir(parents=True, exist_ok=True)

        if not file_path.exists():
            raise AppError(
                f"Source workbook '{file_path}' does not exist.",
                error_code="SOURCE_FILE_NOT_FOUND",
                status_code=404,
            )

        # Resolve sheet name if not specified
        wb_info = ExcelService.get_workbook_info(file_path)
        target_sheet = sheet_name or (wb_info["sheet_names"][0] if wb_info["sheet_names"] else "Sheet")

        if fmt == "xlsx":
            import shutil
            shutil.copy2(file_path, target_path)
            return target_path
        elif fmt == "csv":
            return cls.export_sheet_to_csv(file_path, target_sheet, target_path, delimiter=",")
        elif fmt == "tsv":
            return cls.export_sheet_to_csv(file_path, target_sheet, target_path, delimiter="\t")
        elif fmt == "json":
            return cls.export_sheet_to_json(file_path, target_sheet, target_path)
        elif fmt == "html":
            return cls.export_sheet_to_html(file_path, target_sheet, target_path, title=title)
        elif fmt == "pdf":
            return cls.export_sheet_to_pdf(file_path, target_sheet, target_path, title=title)
        else:
            raise AppError(
                f"Unsupported export format '{export_format}'. Supported: xlsx, csv, tsv, json, html, pdf.",
                error_code="UNSUPPORTED_EXPORT_FORMAT",
                status_code=400,
            )

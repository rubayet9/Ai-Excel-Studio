"""
AI Excel Studio — Ingestion Tool Registrations.

Registers document extraction operations (PDF and Image) in the ToolRegistry.
"""

from pathlib import Path
from typing import Any

from app.application.services.image_ingestion_service import ImageIngestionService
from app.application.services.pdf_ingestion_service import PDFIngestionService
from app.core.constants import ToolPermission
from app.core.logging import get_logger
from app.tools.registry import ToolDefinition, ToolParameter, ToolRegistry

logger = get_logger(__name__)


def register_ingestion_tools(registry: ToolRegistry | None = None) -> None:
    """Register document extraction and conversion tools."""
    reg = registry or ToolRegistry()

    # 1. extract_pdf_tables
    reg.register(ToolDefinition(
        name="extract_pdf_tables",
        description="Extract structured 2D tables from a digital or scanned PDF file.",
        parameters=[
            ToolParameter(name="pdf_path", type="string", description="Path to the source PDF file."),
            ToolParameter(name="pages", type="array", description="Optional page numbers to extract.", required=False),
        ],
        permission=ToolPermission.READ_ONLY,
        handler=lambda params: PDFIngestionService.extract_tables_from_pdf(
            params["pdf_path"],
            pages=params.get("pages"),
        ),
    ))

    # 2. convert_pdf_to_workbook
    reg.register(ToolDefinition(
        name="convert_pdf_to_workbook",
        description="Extract all tables from a PDF and save as a formatted Excel workbook.",
        parameters=[
            ToolParameter(name="pdf_path", type="string", description="Path to the PDF file."),
            ToolParameter(name="output_path", type="string", description="Destination .xlsx path."),
            ToolParameter(name="sheet_prefix", type="string", description="Sheet name prefix.", default="Page"),
        ],
        permission=ToolPermission.FILE_CREATE,
        handler=lambda params: str(PDFIngestionService.pdf_to_workbook(
            params["pdf_path"],
            params["output_path"],
            sheet_prefix=params.get("sheet_prefix", "Page"),
        )),
    ))

    # 3. extract_image_tables
    reg.register(ToolDefinition(
        name="extract_image_tables",
        description="Extract structured table data from an image/scan via OCR/Vision.",
        parameters=[
            ToolParameter(name="image_path", type="string", description="Path to the image file."),
        ],
        permission=ToolPermission.READ_ONLY,
        handler=lambda params: ImageIngestionService._extract_mock_table(Path(params["image_path"])),
    ))

    # 4. convert_image_to_workbook
    def _convert_image_handler(params: dict[str, Any]) -> str:
        data = ImageIngestionService._extract_mock_table(Path(params["image_path"]))
        out_path = Path(params["output_path"])
        out_path.parent.mkdir(parents=True, exist_ok=True)
        from app.application.services.excel_service import ExcelService
        from app.domain.excel_enums import HeaderStyle

        sheet_name = (data.get("table_name") or params.get("sheet_name", "Extracted Image"))[:31]
        wb = ExcelService.create_workbook(out_path, [sheet_name])
        ws = wb[sheet_name]
        for col_idx, header in enumerate(data["headers"], start=1):
            ws.cell(row=1, column=col_idx, value=header)
        for r_idx, row_data in enumerate(data["rows"], start=2):
            for col_idx, val in enumerate(row_data, start=1):
                ws.cell(row=r_idx, column=col_idx, value=val)
        ExcelService.apply_header_style(wb, sheet_name, HeaderStyle.DARK_FILL)
        ExcelService.auto_fit_columns(wb, sheet_name)
        wb.save(str(out_path))
        wb.close()
        return str(out_path)

    reg.register(ToolDefinition(
        name="convert_image_to_workbook",
        description="Extract table from image and create formatted Excel workbook.",
        parameters=[
            ToolParameter(name="image_path", type="string", description="Path to the image file."),
            ToolParameter(name="output_path", type="string", description="Destination .xlsx path."),
            ToolParameter(name="sheet_name", type="string", description="Worksheet name.", default="Extracted Image"),
        ],
        permission=ToolPermission.FILE_CREATE,
        handler=_convert_image_handler,
    ))

    logger.info("Registered Ingestion tools in ToolRegistry")

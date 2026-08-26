"""
AI Excel Studio — Image Ingestion Service Unit Tests.

Tests image preprocessing, table extraction via vision/mock parser, and workbook conversion.
"""

from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from app.application.services.excel_service import ExcelService
from app.application.services.image_ingestion_service import ImageIngestionService
from app.core.exceptions import AppError


def create_sample_image(file_path: Path) -> Path:
    """Create a sample image file with dummy visual table lines."""
    img = Image.new("RGB", (400, 300), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    # Draw table border
    draw.rectangle([20, 20, 380, 280], outline=(0, 0, 0), width=2)
    draw.line([20, 70, 380, 70], fill=(0, 0, 0), width=2)
    draw.line([140, 20, 140, 280], fill=(0, 0, 0), width=1)
    img.save(file_path)
    return file_path


class TestImageIngestion:
    """Tests for ImageIngestionService."""

    def test_nonexistent_image_raises_error(self, tmp_path: Path) -> None:
        fake_path = tmp_path / "ghost.png"
        with pytest.raises(AppError) as exc:
            ImageIngestionService.preprocess_image(fake_path)
        assert exc.value.error_code == "FILE_NOT_FOUND"

    def test_preprocess_image_valid(self, tmp_path: Path) -> None:
        img_path = create_sample_image(tmp_path / "test_table.png")
        processed = ImageIngestionService.preprocess_image(img_path)
        assert processed.mode == "RGB"
        assert processed.size == (400, 300)

    @pytest.mark.asyncio
    async def test_extract_tables_from_image(self, tmp_path: Path) -> None:
        img_path = create_sample_image(tmp_path / "invoice_sample.png")
        data = await ImageIngestionService.extract_tables_from_image(img_path, provider_override="mock")

        assert "headers" in data
        assert "rows" in data
        assert len(data["headers"]) > 0
        assert len(data["rows"]) > 0
        assert data["confidence"] > 0.8

    @pytest.mark.asyncio
    async def test_image_to_workbook(self, tmp_path: Path) -> None:
        img_path = create_sample_image(tmp_path / "receipt_table.jpg")
        out_xlsx = tmp_path / "receipt_output.xlsx"

        result_path = await ImageIngestionService.image_to_workbook(
            img_path,
            out_xlsx,
            sheet_name="Invoice Data",
        )

        assert result_path.exists()

        # Verify workbook contents
        wb = ExcelService.open_workbook(result_path)
        assert len(wb.sheetnames) >= 1
        ws = wb.active
        assert ws.cell(1, 1).value is not None
        wb.close()

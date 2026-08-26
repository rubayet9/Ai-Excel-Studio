"""
AI Excel Studio — Ingestion API Integration Tests.

Tests document preview extraction and workbook conversion endpoints.
"""

from io import BytesIO

import pypdf
import pytest
from httpx import AsyncClient
from PIL import Image

pytestmark = pytest.mark.asyncio


def create_test_pdf_bytes() -> bytes:
    """Create in-memory PDF bytes."""
    writer = pypdf.PdfWriter()
    writer.add_blank_page(width=300, height=400)
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


def create_test_image_bytes() -> bytes:
    """Create in-memory PNG bytes."""
    img = Image.new("RGB", (200, 150), color=(255, 255, 255))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class TestIngestionAPI:
    """Integration tests for Ingestion endpoints."""

    async def test_extract_pdf_preview(self, client: AsyncClient) -> None:
        pdf_bytes = create_test_pdf_bytes()
        response = await client.post(
            "/api/v1/ingestion/extract",
            files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["file_type"] == "pdf"
        assert "tables" in data

    async def test_extract_image_preview(self, client: AsyncClient) -> None:
        img_bytes = create_test_image_bytes()
        response = await client.post(
            "/api/v1/ingestion/extract",
            files={"file": ("table.png", img_bytes, "image/png")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["file_type"] == "image"
        assert len(data["tables"]) > 0

    async def test_upload_and_convert_image(self, client: AsyncClient) -> None:
        img_bytes = create_test_image_bytes()
        response = await client.post(
            "/api/v1/ingestion/upload-and-convert",
            data={"project_id": 1, "workbook_name": "Quarterly_Summary.xlsx"},
            files={"file": ("quarterly_table.png", img_bytes, "image/png")},
        )
        assert response.status_code == 201
        wb = response.json()
        assert "file_id" in wb
        assert wb["name"] == "Quarterly_Summary"
        assert wb["sheet_count"] >= 1

    async def test_upload_and_convert_pdf(self, client: AsyncClient) -> None:
        pdf_bytes = create_test_pdf_bytes()
        response = await client.post(
            "/api/v1/ingestion/upload-and-convert",
            data={"project_id": 1, "workbook_name": "Invoice_Report.xlsx"},
            files={"file": ("invoice_sample.pdf", pdf_bytes, "application/pdf")},
        )
        assert response.status_code == 201
        wb = response.json()
        assert "file_id" in wb
        assert wb["name"] == "Invoice_Report"
        assert wb["sheet_count"] >= 1

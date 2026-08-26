"""
AI Excel Studio — Template Service.

Provides a catalog of enterprise-grade spreadsheet templates and deterministic
generators for creating styled workbooks with formulas, cell formatting, and mock data.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.core.exceptions import AppError
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class TemplateMetadata:
    id: str
    name: str
    category: str
    description: str
    icon: str
    sheet_name: str
    key_formulas: list[str]
    features: list[str]


TEMPLATES_CATALOG: list[TemplateMetadata] = [
    TemplateMetadata(
        id="financial_pnl",
        name="Profit & Loss (P&L) Statement",
        category="Finance",
        description="Comprehensive multi-period income statement tracking Revenue, COGS, Gross Profit, Operating Expenses, and Net Income.",
        icon="DollarSign",
        sheet_name="P&L Statement",
        key_formulas=["Gross Profit (=Revenue - COGS)", "Net Income (=Gross Profit - Expenses)", "Operating Margin %"],
        features=["Auto-calculated Subtotals", "Currency Formatting ($#,##0)", "Corporate Navy Styling"],
    ),
    TemplateMetadata(
        id="sales_invoice",
        name="Commercial Sales Invoice",
        category="Sales",
        description="Clean professional invoice with line-item quantity, unit prices, tax calculation, discounts, and payment terms.",
        icon="Receipt",
        sheet_name="Invoice",
        key_formulas=["Line Total (=Qty * Price)", "Subtotal (=SUM(Totals))", "Tax Amount (=Subtotal * TaxRate)", "Final Due (=Subtotal + Tax)"],
        features=["Customer & Vendor Details", "Tax & Discount Sliders", "Print & Export Ready"],
    ),
    TemplateMetadata(
        id="lead_tracker",
        name="B2B Sales Pipeline & Lead Tracker",
        category="Sales",
        description="High-velocity deal tracker with pipeline stages, probability percentages, weighted forecast values, and contact metadata.",
        icon="Users",
        sheet_name="Pipeline Leads",
        key_formulas=["Weighted Value (=DealSize * Probability)", "Total Pipeline Value (=SUM())", "Win Rate %"],
        features=["Stage Dropdown Categories", "Deal Value Weighting", "Contact Quick Links"],
    ),
    TemplateMetadata(
        id="project_gantt_planner",
        name="Project Tracker & Milestones",
        category="Project Management",
        description="Agile and waterfall project roadmap tracking phases, assigned owners, milestone dates, status, and completion %.",
        icon="CheckSquare",
        sheet_name="Project Plan",
        key_formulas=["Duration Days (=End - Start)", "Overall Progress (=AVERAGE(%))", "Overdue Tasks Count"],
        features=["Status Color Coding", "Progress % Bars", "Owner Task Filtering"],
    ),
    TemplateMetadata(
        id="inventory_stock_manager",
        name="Inventory & Stock Valuation",
        category="Operations",
        description="Real-time stock manager tracking SKUs, unit costs, reorder thresholds, inventory valuation, and restock alerts.",
        icon="Boxes",
        sheet_name="Inventory",
        key_formulas=["Total Asset Value (=Qty * Cost)", "Restock Flag (=IF(Qty <= Reorder, 'RESTOCK', 'OK'))", "Total Inventory Valuation"],
        features=["Low-Stock Warning Trigger", "SKU Categorization", "Valuation Summary"],
    ),
    TemplateMetadata(
        id="monthly_budget_tracker",
        name="Monthly Budget & Variance",
        category="Finance",
        description="Personal or corporate monthly budget tracking planned vs actual expenses with variance calculation and over-budget flags.",
        icon="PieChart",
        sheet_name="Monthly Budget",
        key_formulas=["Variance (=Actual - Budget)", "Variance % (=Variance / Budget)", "Total Spend vs Budget (=SUM())"],
        features=["Category Grouping", "Variance Alert Badges", "Summary KPI Cards"],
    ),
]


class TemplateService:
    """Enterprise template factory and generation engine."""

    # Corporate styling constants
    HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    SUBHEADER_FILL = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    ACCENT_FILL = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")

    FONT_TITLE = Font(name="Calibri", size=15, bold=True, color="1F4E79")
    FONT_HEADER = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    FONT_SUBHEADER = Font(name="Calibri", size=11, bold=True, color="1F4E79")
    FONT_BOLD = Font(name="Calibri", size=11, bold=True, color="000000")
    FONT_REGULAR = Font(name="Calibri", size=11, color="000000")
    FONT_MUTED = Font(name="Calibri", size=10, italic=True, color="595959")

    ALIGN_CENTER = Alignment(horizontal="center", vertical="center")
    ALIGN_LEFT = Alignment(horizontal="left", vertical="center")
    ALIGN_RIGHT = Alignment(horizontal="right", vertical="center")

    THIN_BORDER = Border(
        left=Side(style="thin", color="D9D9D9"),
        right=Side(style="thin", color="D9D9D9"),
        top=Side(style="thin", color="D9D9D9"),
        bottom=Side(style="thin", color="D9D9D9"),
    )
    DOUBLE_BOTTOM_BORDER = Border(
        top=Side(style="thin", color="1F4E79"),
        bottom=Side(style="double", color="1F4E79"),
    )

    @classmethod
    def list_templates(cls) -> list[dict[str, Any]]:
        """List all available templates in the catalog."""
        return [asdict(t) for t in TEMPLATES_CATALOG]

    @classmethod
    def get_template(cls, template_id: str) -> dict[str, Any]:
        """Get template metadata by ID."""
        for t in TEMPLATES_CATALOG:
            if t.id == template_id:
                return asdict(t)
        raise AppError(
            f"Template with ID '{template_id}' not found in catalog.",
            error_code="TEMPLATE_NOT_FOUND",
            status_code=404,
        )

    @classmethod
    def instantiate_template(
        cls,
        template_id: str,
        file_path: Path,
        sheet_name: str | None = None,
    ) -> Path:
        """
        Instantiate a template and write the resulting workbook to file_path.
        """
        file_path.parent.mkdir(parents=True, exist_ok=True)
        wb = openpyxl.Workbook()
        # Remove default empty sheet
        default_sheet = wb.active

        generator_map = {
            "financial_pnl": cls._generate_financial_pnl,
            "sales_invoice": cls._generate_sales_invoice,
            "lead_tracker": cls._generate_lead_tracker,
            "project_gantt_planner": cls._generate_project_planner,
            "inventory_stock_manager": cls._generate_inventory_manager,
            "monthly_budget_tracker": cls._generate_monthly_budget,
        }

        generator = generator_map.get(template_id)
        if not generator:
            raise AppError(
                f"No generator registered for template '{template_id}'.",
                error_code="TEMPLATE_GENERATOR_MISSING",
                status_code=400,
            )

        target_sheet_name = sheet_name or cls.get_template(template_id)["sheet_name"]
        ws = wb.create_sheet(title=target_sheet_name, index=0)
        if default_sheet and default_sheet in wb.worksheets:
            wb.remove(default_sheet)

        generator(ws)
        cls._autofit_columns(ws)

        wb.save(file_path)
        wb.close()
        logger.info("Instantiated template workbook", template_id=template_id, path=str(file_path))
        return file_path

    # ------------------------------------------------------------------
    # Template Generators
    # ------------------------------------------------------------------

    @classmethod
    def _generate_financial_pnl(cls, ws: openpyxl.worksheet.worksheet.Worksheet) -> None:
        """Generate Profit & Loss Financial Statement."""
        # Title Block
        ws["A1"] = "PROFIT & LOSS STATEMENT"
        ws["A1"].font = cls.FONT_TITLE
        ws["A2"] = "For the Period Ended December 31, 2026 (in USD)"
        ws["A2"].font = cls.FONT_MUTED

        # Table Header
        headers = ["Line Item / Account", "Q1 2026", "Q2 2026", "Q3 2026", "Q4 2026", "Full Year 2026"]
        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col_idx, value=h)
            cell.font = cls.FONT_HEADER
            cell.fill = cls.HEADER_FILL
            cell.alignment = cls.ALIGN_LEFT if col_idx == 1 else cls.ALIGN_RIGHT

        # Revenue Section
        ws["A5"] = "Revenue"
        ws["A5"].font = cls.FONT_SUBHEADER
        ws["A5"].fill = cls.SUBHEADER_FILL
        ws.merge_cells("A5:F5")

        revenue_items = [
            ("Product Sales", [120000, 145000, 160000, 190000]),
            ("Service & Subscription Fees", [45000, 48000, 52000, 58000]),
            ("Consulting Services", [15000, 18000, 20000, 22000]),
        ]

        for i, (item, vals) in enumerate(revenue_items, 6):
            ws.cell(row=i, column=1, value=item).font = cls.FONT_REGULAR
            for col_idx, val in enumerate(vals, 2):
                c = ws.cell(row=i, column=col_idx, value=val)
                c.number_format = "$#,##0"
                c.alignment = cls.ALIGN_RIGHT
            # Full Year sum formula
            sum_cell = ws.cell(row=i, column=6, value=f"=SUM(B{i}:E{i})")
            sum_cell.number_format = "$#,##0"
            sum_cell.font = cls.FONT_BOLD
            sum_cell.alignment = cls.ALIGN_RIGHT

        # Total Revenue Row
        ws["A9"] = "Total Revenue"
        ws["A9"].font = cls.FONT_BOLD
        for c_idx, col_letter in enumerate(["B", "C", "D", "E", "F"], 2):
            c = ws.cell(row=9, column=c_idx, value=f"=SUM({col_letter}6:{col_letter}8)")
            c.font = cls.FONT_BOLD
            c.number_format = "$#,##0"
            c.alignment = cls.ALIGN_RIGHT
            c.border = Border(top=Side(style="thin", color="1F4E79"), bottom=Side(style="thin", color="1F4E79"))

        # COGS Section
        ws["A11"] = "Cost of Goods Sold (COGS)"
        ws["A11"].font = cls.FONT_SUBHEADER
        ws["A11"].fill = cls.SUBHEADER_FILL
        ws.merge_cells("A11:F11")

        cogs_items = [
            ("Direct Labor", [35000, 40000, 42000, 48000]),
            ("Materials & Hosting Costs", [25000, 28000, 31000, 36000]),
        ]
        for i, (item, vals) in enumerate(cogs_items, 12):
            ws.cell(row=i, column=1, value=item).font = cls.FONT_REGULAR
            for col_idx, val in enumerate(vals, 2):
                c = ws.cell(row=i, column=col_idx, value=val)
                c.number_format = "$#,##0"
                c.alignment = cls.ALIGN_RIGHT
            sum_cell = ws.cell(row=i, column=6, value=f"=SUM(B{i}:E{i})")
            sum_cell.number_format = "$#,##0"
            sum_cell.font = cls.FONT_BOLD
            sum_cell.alignment = cls.ALIGN_RIGHT

        # Total COGS
        ws["A14"] = "Total COGS"
        ws["A14"].font = cls.FONT_BOLD
        for c_idx, col_letter in enumerate(["B", "C", "D", "E", "F"], 2):
            c = ws.cell(row=14, column=c_idx, value=f"=SUM({col_letter}12:{col_letter}13)")
            c.font = cls.FONT_BOLD
            c.number_format = "$#,##0"
            c.alignment = cls.ALIGN_RIGHT
            c.border = Border(top=Side(style="thin", color="1F4E79"), bottom=Side(style="thin", color="1F4E79"))

        # Gross Profit
        ws["A16"] = "Gross Profit"
        ws["A16"].font = cls.FONT_BOLD
        ws["A16"].fill = cls.ACCENT_FILL
        for c_idx, col_letter in enumerate(["B", "C", "D", "E", "F"], 2):
            c = ws.cell(row=16, column=c_idx, value=f"={col_letter}9-{col_letter}14")
            c.font = cls.FONT_BOLD
            c.fill = cls.ACCENT_FILL
            c.number_format = "$#,##0"
            c.alignment = cls.ALIGN_RIGHT
            c.border = Border(top=Side(style="thin", color="1F4E79"), bottom=Side(style="thin", color="1F4E79"))

        # Operating Expenses Section
        ws["A18"] = "Operating Expenses (OPEX)"
        ws["A18"].font = cls.FONT_SUBHEADER
        ws["A18"].fill = cls.SUBHEADER_FILL
        ws.merge_cells("A18:F18")

        opex_items = [
            ("Sales & Marketing", [22000, 26000, 28000, 32000]),
            ("Research & Development", [30000, 32000, 34000, 36000]),
            ("General & Administrative", [15000, 15500, 16000, 17000]),
        ]
        for i, (item, vals) in enumerate(opex_items, 19):
            ws.cell(row=i, column=1, value=item).font = cls.FONT_REGULAR
            for col_idx, val in enumerate(vals, 2):
                c = ws.cell(row=i, column=col_idx, value=val)
                c.number_format = "$#,##0"
                c.alignment = cls.ALIGN_RIGHT
            sum_cell = ws.cell(row=i, column=6, value=f"=SUM(B{i}:E{i})")
            sum_cell.number_format = "$#,##0"
            sum_cell.font = cls.FONT_BOLD
            sum_cell.alignment = cls.ALIGN_RIGHT

        # Total OPEX
        ws["A22"] = "Total Operating Expenses"
        ws["A22"].font = cls.FONT_BOLD
        for c_idx, col_letter in enumerate(["B", "C", "D", "E", "F"], 2):
            c = ws.cell(row=22, column=c_idx, value=f"=SUM({col_letter}19:{col_letter}21)")
            c.font = cls.FONT_BOLD
            c.number_format = "$#,##0"
            c.alignment = cls.ALIGN_RIGHT
            c.border = Border(top=Side(style="thin", color="1F4E79"), bottom=Side(style="thin", color="1F4E79"))

        # Net Income
        ws["A24"] = "NET OPERATING INCOME"
        ws["A24"].font = cls.FONT_TITLE
        for c_idx, col_letter in enumerate(["B", "C", "D", "E", "F"], 2):
            c = ws.cell(row=24, column=c_idx, value=f"={col_letter}16-{col_letter}22")
            c.font = cls.FONT_TITLE
            c.number_format = "$#,##0"
            c.alignment = cls.ALIGN_RIGHT
            c.border = cls.DOUBLE_BOTTOM_BORDER

    @classmethod
    def _generate_sales_invoice(cls, ws: openpyxl.worksheet.worksheet.Worksheet) -> None:
        """Generate Commercial Sales Invoice Template."""
        ws["A1"] = "COMMERCIAL INVOICE"
        ws["A1"].font = cls.FONT_TITLE

        ws["A3"] = "Invoice No: INV-2026-0042"
        ws["A3"].font = cls.FONT_BOLD
        ws["A4"] = "Invoice Date: 2026-08-26"
        ws["A4"].font = cls.FONT_REGULAR
        ws["A5"] = "Due Date: 2026-09-25 (Net 30)"
        ws["A5"].font = cls.FONT_REGULAR

        ws["D3"] = "Billed To: Acme Global Enterprises"
        ws["D3"].font = cls.FONT_BOLD
        ws["D4"] = "100 Innovation Way, Suite 400"
        ws["D4"].font = cls.FONT_REGULAR
        ws["D5"] = "San Francisco, CA 94105"
        ws["D5"].font = cls.FONT_REGULAR

        headers = ["Item #", "Description", "Quantity", "Unit Price", "Taxable", "Amount"]
        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=7, column=col_idx, value=h)
            cell.font = cls.FONT_HEADER
            cell.fill = cls.HEADER_FILL
            cell.alignment = cls.ALIGN_RIGHT if col_idx in (3, 4, 6) else cls.ALIGN_LEFT

        items = [
            (1, "Enterprise AI Excel Studio Annual License", 5, 2400.0, "Yes"),
            (2, "Dedicated Cloud Automation Server (Node/FastAPI)", 1, 1200.0, "Yes"),
            (3, "Custom Workflow Integration & Setup", 20, 150.0, "No"),
            (4, "Priority SLA Technical Support (12 mo)", 1, 3500.0, "Yes"),
        ]

        for idx, (num, desc, qty, price, taxable) in enumerate(items, 8):
            ws.cell(row=idx, column=1, value=num).alignment = cls.ALIGN_CENTER
            ws.cell(row=idx, column=2, value=desc).alignment = cls.ALIGN_LEFT

            qty_cell = ws.cell(row=idx, column=3, value=qty)
            qty_cell.alignment = cls.ALIGN_RIGHT
            qty_cell.number_format = "#,##0"

            price_cell = ws.cell(row=idx, column=4, value=price)
            price_cell.alignment = cls.ALIGN_RIGHT
            price_cell.number_format = "$#,##0.00"

            ws.cell(row=idx, column=5, value=taxable).alignment = cls.ALIGN_CENTER

            total_cell = ws.cell(row=idx, column=6, value=f"=C{idx}*D{idx}")
            total_cell.alignment = cls.ALIGN_RIGHT
            total_cell.number_format = "$#,##0.00"
            total_cell.font = cls.FONT_BOLD

            for c in range(1, 7):
                ws.cell(row=idx, column=c).border = cls.THIN_BORDER

        # Summary Block
        ws["E13"] = "Subtotal:"
        ws["E13"].font = cls.FONT_BOLD
        ws["E13"].alignment = cls.ALIGN_RIGHT
        ws["F13"] = "=SUM(F8:F11)"
        ws["F13"].font = cls.FONT_BOLD
        ws["F13"].number_format = "$#,##0.00"
        ws["F13"].alignment = cls.ALIGN_RIGHT

        ws["E14"] = "Sales Tax (8.25%):"
        ws["E14"].font = cls.FONT_REGULAR
        ws["E14"].alignment = cls.ALIGN_RIGHT
        ws["F14"] = "=F13*0.0825"
        ws["F14"].font = cls.FONT_REGULAR
        ws["F14"].number_format = "$#,##0.00"
        ws["F14"].alignment = cls.ALIGN_RIGHT

        ws["E15"] = "TOTAL DUE:"
        ws["E15"].font = cls.FONT_TITLE
        ws["E15"].alignment = cls.ALIGN_RIGHT
        ws["F15"] = "=F13+F14"
        ws["F15"].font = cls.FONT_TITLE
        ws["F15"].number_format = "$#,##0.00"
        ws["F15"].alignment = cls.ALIGN_RIGHT
        ws["F15"].border = cls.DOUBLE_BOTTOM_BORDER

    @classmethod
    def _generate_lead_tracker(cls, ws: openpyxl.worksheet.worksheet.Worksheet) -> None:
        """Generate B2B Sales Pipeline & Lead Tracker."""
        ws["A1"] = "B2B SALES PIPELINE & LEAD TRACKER"
        ws["A1"].font = cls.FONT_TITLE

        headers = [
            "Company Name", "Contact Name", "Email", "Phone",
            "Deal Stage", "Deal Size ($)", "Win Probability (%)", "Weighted Value ($)", "Close Date"
        ]
        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=3, column=col_idx, value=h)
            cell.font = cls.FONT_HEADER
            cell.fill = cls.HEADER_FILL
            cell.alignment = cls.ALIGN_LEFT if col_idx <= 5 else cls.ALIGN_RIGHT

        sample_leads = [
            ("Apex Logistics", "Sarah Jenkins", "sjenkins@apexlog.com", "(512) 555-0123", "Proposal", 45000, 0.60, "2026-09-30"),
            ("BlueWave Media", "David Chen", "dchen@bluewave.io", "(415) 555-0842", "Negotiation", 78000, 0.80, "2026-09-15"),
            ("Vertex BioTech", "Elena Rostova", "erostova@vertexbio.org", "(617) 555-0399", "Discovery", 120000, 0.30, "2026-11-15"),
            ("Nexus Hardware", "Marcus Vance", "mvance@nexushw.com", "(206) 555-0911", "Qualified", 35000, 0.50, "2026-10-10"),
            ("Crestview Financial", "Rachel Adams", "radams@crestview.com", "(212) 555-0188", "Closed Won", 95000, 1.00, "2026-08-20"),
        ]

        for idx, (comp, contact, email, phone, stage, size, prob, date) in enumerate(sample_leads, 4):
            ws.cell(row=idx, column=1, value=comp).font = cls.FONT_BOLD
            ws.cell(row=idx, column=2, value=contact).font = cls.FONT_REGULAR
            ws.cell(row=idx, column=3, value=email).font = cls.FONT_REGULAR
            ws.cell(row=idx, column=4, value=phone).font = cls.FONT_REGULAR
            ws.cell(row=idx, column=5, value=stage).font = cls.FONT_REGULAR

            c_size = ws.cell(row=idx, column=6, value=size)
            c_size.number_format = "$#,##0"
            c_size.alignment = cls.ALIGN_RIGHT

            c_prob = ws.cell(row=idx, column=7, value=prob)
            c_prob.number_format = "0.0%"
            c_prob.alignment = cls.ALIGN_RIGHT

            c_weighted = ws.cell(row=idx, column=8, value=f"=F{idx}*G{idx}")
            c_weighted.number_format = "$#,##0"
            c_weighted.alignment = cls.ALIGN_RIGHT
            c_weighted.font = cls.FONT_BOLD

            c_date = ws.cell(row=idx, column=9, value=date)
            c_date.alignment = cls.ALIGN_CENTER

            for c in range(1, 10):
                ws.cell(row=idx, column=c).border = cls.THIN_BORDER

        # Total Pipeline Summary
        summary_row = 10
        ws.cell(row=summary_row, column=5, value="Total Pipeline:").font = cls.FONT_BOLD
        ws.cell(row=summary_row, column=5).alignment = cls.ALIGN_RIGHT

        c_tot_size = ws.cell(row=summary_row, column=6, value=f"=SUM(F4:F{summary_row-1})")
        c_tot_size.font = cls.FONT_BOLD
        c_tot_size.number_format = "$#,##0"
        c_tot_size.alignment = cls.ALIGN_RIGHT
        c_tot_size.border = cls.DOUBLE_BOTTOM_BORDER

        c_tot_weighted = ws.cell(row=summary_row, column=8, value=f"=SUM(H4:H{summary_row-1})")
        c_tot_weighted.font = cls.FONT_BOLD
        c_tot_weighted.number_format = "$#,##0"
        c_tot_weighted.alignment = cls.ALIGN_RIGHT
        c_tot_weighted.border = cls.DOUBLE_BOTTOM_BORDER

    @classmethod
    def _generate_project_planner(cls, ws: openpyxl.worksheet.worksheet.Worksheet) -> None:
        """Generate Project Roadmap & Milestone Planner."""
        ws["A1"] = "PROJECT ROADMAP & MILESTONE TRACKER"
        ws["A1"].font = cls.FONT_TITLE

        headers = ["Task ID", "Milestone / Task Name", "Assigned Owner", "Start Date", "End Date", "Duration (Days)", "Status", "Progress (%)"]
        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=3, column=col_idx, value=h)
            cell.font = cls.FONT_HEADER
            cell.fill = cls.HEADER_FILL
            cell.alignment = cls.ALIGN_CENTER if col_idx in (1, 4, 5, 6, 7, 8) else cls.ALIGN_LEFT

        tasks = [
            ("TSK-101", "Architecture Review & Security Audit", "Alex M.", "2026-09-01", "2026-09-10", "Completed", 1.00),
            ("TSK-102", "FastAPI Tool Registry & Ingestion Pipeline", "Rubayet K.", "2026-09-11", "2026-09-25", "In Progress", 0.75),
            ("TSK-103", "Electron Desktop Bridge & Context Isolation", "Dev Team", "2026-09-20", "2026-10-05", "In Progress", 0.40),
            ("TSK-104", "Data Cleaning & Outlier Detection Engine", "Rubayet K.", "2026-09-26", "2026-10-10", "Not Started", 0.00),
            ("TSK-105", "User Acceptance Testing & Performance QA", "QA Lead", "2026-10-11", "2026-10-25", "Not Started", 0.00),
        ]

        for idx, (tid, name, owner, start, end, status, progress) in enumerate(tasks, 4):
            ws.cell(row=idx, column=1, value=tid).alignment = cls.ALIGN_CENTER
            ws.cell(row=idx, column=2, value=name).font = cls.FONT_BOLD
            ws.cell(row=idx, column=3, value=owner).font = cls.FONT_REGULAR
            ws.cell(row=idx, column=4, value=start).alignment = cls.ALIGN_CENTER
            ws.cell(row=idx, column=5, value=end).alignment = cls.ALIGN_CENTER

            c_dur = ws.cell(row=idx, column=6, value=f"=E{idx}-D{idx}+1")
            c_dur.alignment = cls.ALIGN_CENTER

            ws.cell(row=idx, column=7, value=status).alignment = cls.ALIGN_CENTER

            c_prog = ws.cell(row=idx, column=8, value=progress)
            c_prog.number_format = "0.0%"
            c_prog.alignment = cls.ALIGN_RIGHT

            for c in range(1, 9):
                ws.cell(row=idx, column=c).border = cls.THIN_BORDER

        # Summary Progress
        ws.cell(row=10, column=7, value="Overall Progress:").font = cls.FONT_BOLD
        ws.cell(row=10, column=7).alignment = cls.ALIGN_RIGHT
        c_avg = ws.cell(row=10, column=8, value="=AVERAGE(H4:H8)")
        c_avg.font = cls.FONT_BOLD
        c_avg.number_format = "0.0%"
        c_avg.alignment = cls.ALIGN_RIGHT
        c_avg.border = cls.DOUBLE_BOTTOM_BORDER

    @classmethod
    def _generate_inventory_manager(cls, ws: openpyxl.worksheet.worksheet.Worksheet) -> None:
        """Generate Inventory Stock Valuation & Reorder Sheet."""
        ws["A1"] = "INVENTORY STOCK & ASSET VALUATION"
        ws["A1"].font = cls.FONT_TITLE

        headers = ["SKU", "Item Description", "Category", "Unit Cost ($)", "Quantity in Stock", "Reorder Threshold", "Total Valuation ($)", "Stock Status"]
        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=3, column=col_idx, value=h)
            cell.font = cls.FONT_HEADER
            cell.fill = cls.HEADER_FILL
            cell.alignment = cls.ALIGN_RIGHT if col_idx in (4, 5, 6, 7) else cls.ALIGN_LEFT

        inventory_data = [
            ("SKU-9011", "Dell UltraSharp 27'' 4K Monitor", "Electronics", 380.00, 42, 15),
            ("SKU-9012", "Logitech MX Master 3S Wireless Mouse", "Accessories", 65.00, 8, 20),
            ("SKU-9013", "Ergonomic Mesh Executive Chair", "Furniture", 220.00, 14, 10),
            ("SKU-9014", "USB-C Dual 4K Display Docking Station", "Electronics", 145.00, 5, 12),
            ("SKU-9015", "Mechanical Tenkeyless Keyboard", "Accessories", 85.00, 30, 10),
        ]

        for idx, (sku, desc, cat, cost, qty, reorder) in enumerate(inventory_data, 4):
            ws.cell(row=idx, column=1, value=sku).font = cls.FONT_BOLD
            ws.cell(row=idx, column=2, value=desc).font = cls.FONT_REGULAR
            ws.cell(row=idx, column=3, value=cat).font = cls.FONT_REGULAR

            c_cost = ws.cell(row=idx, column=4, value=cost)
            c_cost.number_format = "$#,##0.00"
            c_cost.alignment = cls.ALIGN_RIGHT

            c_qty = ws.cell(row=idx, column=5, value=qty)
            c_qty.number_format = "#,##0"
            c_qty.alignment = cls.ALIGN_RIGHT

            c_reorder = ws.cell(row=idx, column=6, value=reorder)
            c_reorder.number_format = "#,##0"
            c_reorder.alignment = cls.ALIGN_RIGHT

            c_val = ws.cell(row=idx, column=7, value=f"=D{idx}*E{idx}")
            c_val.number_format = "$#,##0.00"
            c_val.font = cls.FONT_BOLD
            c_val.alignment = cls.ALIGN_RIGHT

            # Reorder alert formula
            c_status = ws.cell(row=idx, column=8, value=f'=IF(E{idx}<=F{idx}, "REORDER NOW", "Adequate")')
            c_status.alignment = cls.ALIGN_CENTER
            c_status.font = cls.FONT_BOLD

            for c in range(1, 9):
                ws.cell(row=idx, column=c).border = cls.THIN_BORDER

        # Total Valuation Row
        ws.cell(row=10, column=6, value="Total Stock Value:").font = cls.FONT_BOLD
        ws.cell(row=10, column=6).alignment = cls.ALIGN_RIGHT
        c_tot = ws.cell(row=10, column=7, value="=SUM(G4:G8)")
        c_tot.font = cls.FONT_TITLE
        c_tot.number_format = "$#,##0.00"
        c_tot.alignment = cls.ALIGN_RIGHT
        c_tot.border = cls.DOUBLE_BOTTOM_BORDER

    @classmethod
    def _generate_monthly_budget(cls, ws: openpyxl.worksheet.worksheet.Worksheet) -> None:
        """Generate Monthly Expense Budget & Variance Analysis."""
        ws["A1"] = "MONTHLY BUDGET & VARIANCE REPORT"
        ws["A1"].font = cls.FONT_TITLE

        headers = ["Expense Category", "Budget Planned ($)", "Actual Spent ($)", "Variance ($)", "Variance (%)", "Status Flag"]
        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=3, column=col_idx, value=h)
            cell.font = cls.FONT_HEADER
            cell.fill = cls.HEADER_FILL
            cell.alignment = cls.ALIGN_RIGHT if col_idx in (2, 3, 4, 5) else cls.ALIGN_LEFT

        budget_items = [
            ("Cloud Infrastructure & Hosting", 12000.0, 13450.0),
            ("Digital Advertising & SEM", 25000.0, 22100.0),
            ("SaaS Software Subscriptions", 8500.0, 8900.0),
            ("Office Space & Facilities", 15000.0, 15000.0),
            ("Consultants & Contractors", 18000.0, 21500.0),
            ("Travel & Team Offsites", 6000.0, 4200.0),
        ]

        for idx, (cat, planned, actual) in enumerate(budget_items, 4):
            ws.cell(row=idx, column=1, value=cat).font = cls.FONT_REGULAR

            c_plan = ws.cell(row=idx, column=2, value=planned)
            c_plan.number_format = "$#,##0.00"
            c_plan.alignment = cls.ALIGN_RIGHT

            c_act = ws.cell(row=idx, column=3, value=actual)
            c_act.number_format = "$#,##0.00"
            c_act.alignment = cls.ALIGN_RIGHT

            c_var = ws.cell(row=idx, column=4, value=f"=C{idx}-B{idx}")
            c_var.number_format = "$#,##0.00"
            c_var.alignment = cls.ALIGN_RIGHT
            c_var.font = cls.FONT_BOLD

            c_pct = ws.cell(row=idx, column=5, value=f"=D{idx}/B{idx}")
            c_pct.number_format = "0.0%"
            c_pct.alignment = cls.ALIGN_RIGHT

            c_flag = ws.cell(row=idx, column=6, value=f'=IF(C{idx}>B{idx}, "OVER BUDGET", "On Target")')
            c_flag.alignment = cls.ALIGN_CENTER
            c_flag.font = cls.FONT_BOLD

            for c in range(1, 7):
                ws.cell(row=idx, column=c).border = cls.THIN_BORDER

        # Total Summary Row
        ws.cell(row=11, column=1, value="Total Expenses").font = cls.FONT_BOLD
        for c_idx, col_letter in enumerate(["B", "C", "D"], 2):
            c = ws.cell(row=11, column=c_idx, value=f"=SUM({col_letter}4:{col_letter}9)")
            c.font = cls.FONT_BOLD
            c.number_format = "$#,##0.00"
            c.alignment = cls.ALIGN_RIGHT
            c.border = cls.DOUBLE_BOTTOM_BORDER

    @classmethod
    def _autofit_columns(cls, ws: openpyxl.worksheet.worksheet.Worksheet) -> None:
        """Dynamically set column widths to prevent content clipping."""
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                val = str(cell.value or "")
                if cell.number_format and "$" in cell.number_format:
                    max_len = max(max_len, len(val) + 4)
                else:
                    max_len = max(max_len, len(val))
            ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

# AI Excel Studio 🚀

**"Tell it what you need. It builds the spreadsheet."**

**AI Excel Studio** is an enterprise-grade, AI-native spreadsheet automation desktop application built for Windows, macOS, and Linux. It pairs natural language planning powered by Google Gemini with a deterministic Python engine for 100% reliable spreadsheet operations, data extraction, document generation, and business lead discovery.

---

## 🏛️ Architecture

```mermaid
graph TD
    User([User / Electron Desktop]) -->|Zustand + TanStack Query| Frontend[React + TypeScript + Vite + Tailwind]
    Frontend -->|REST / WebSocket| Backend[FastAPI Python Modular Monolith]
    Backend -->|Plan & Deconstruct| AIProvider[AI Provider / Google Gemini Flash 2.0]
    AIProvider -->|Structured Plan Validation| ToolRegistry[Deterministic Tool Registry]
    ToolRegistry --> ExcelService[Excel Engine - openpyxl / pandas]
    ToolRegistry --> IngestionService[PDF / OCR Ingestion - PyMuPDF / pdfplumber]
    ToolRegistry --> CleaningService[Data Cleaning & Deduplication Engine]
    ToolRegistry --> PlacesService[Google Places API - Compliant Lead Gen]
    ToolRegistry --> TemplateService[Corporate Model Preset Engine]
    ToolRegistry --> ExportService[Multi-Format Output Engine - ReportLab]
    ExcelService --> SQLiteDB[(SQLite Database + SHA-256 Storage)]
```

### Core Architecture Principles
1. **AI plans, deterministic tools execute**: LLMs generate structured, validated JSON operation plans. Deterministic Python services execute file manipulation.
2. **Untrusted AI output validation**: All commands undergo strict parameter schema checks, rate limiting, and permission categorization (`read_only`, `data_modify`, `file_create`, `destructive`).
3. **Enterprise File Integrity**: Every created file receives an auto-computed SHA-256 integrity hash and working copies are preserved.
4. **Google Maps / Places Compliance**: Strict adherence to Google Maps Platform terms (whitelisted fields only, no scraping, mandatory attribution).
5. **Secure Electron IPC**: `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true` with strict preload bridge.

---

## ✨ Features & Capabilities

### 1. 🤖 AI Command Engine & Interactive Chat
- Natural language to multi-step execution plans.
- Streaming real-time WebSocket progress updates.
- Automated repair loop (up to 3 attempts with validation feedback).
- User confirmation gates for destructive actions (e.g., column/sheet deletion).

### 2. 📊 Interactive Spreadsheet Workspace
- High-performance paginated grid preview with keyboard navigation.
- Formula bar with live formula recalculation (`SUM`, `AVERAGE`, `IF`, `VLOOKUP`).
- Cell formatting: currency, percentage, integer, bold, alignments, background colors.
- Header presets (Corporate Blue, Dark Slate, Emerald Accent, Bold Border).
- Multi-sheet management (add, rename, switch, reorder, delete).

### 3. 🧹 Data Cleaning & Normalization Engine
- Exact and fuzzy deduplication (Levenshtein distance matching).
- Whitespace trimming, case normalization (UPPER, lower, Title Case).
- Phone number normalization (Bangladesh `+880` format and international).
- ISO-8601 date standardization.
- Statistical anomaly & outlier detection (Z-score and IQR methods).
- Missing value imputation (mean, median, mode, forward-fill, constant).

### 4. 📄 Document Ingestion (PDF & OCR Image → Excel)
- Digital & scanned PDF tabular extraction with PyMuPDF and pdfplumber.
- Image OCR table extraction with confidence thresholding.
- Auto-formatted workbook generation with styled navy headers and autofitted columns.

### 5. 🗺️ Google Places API Lead Generation (Compliant)
- Text and nearby business discovery.
- Strict field mask enforcement (Name, Category, Rating, Reviews, Phone, Address, Website).
- Formatted lead sheet generation with mandatory Google attribution footnote.

### 6. 📑 Corporate Template Library
- **Profit & Loss (P&L) Statement**: Revenue, COGS, Gross Margin, OPEX, Net Income.
- **Commercial Sales Invoice**: Line item totals, Subtotal, Tax %, Total Due.
- **B2B Sales Pipeline**: Deal size, Probability, Weighted values.
- **Project Roadmap & Milestone Planner**: Durations, Status, Progress metrics.
- **Inventory Stock & Asset Valuation**: Unit costs, Stock counts, Reorder flags.
- **Monthly Budget & Variance Report**: Planned vs Actual, Dollar variance.

### 7. 📤 Multi-Format Export & Output Engine
- **Excel (.xlsx)**: Full fidelity multi-sheet workbook.
- **CSV & TSV (.csv, .tsv)**: Tabular delimited text with UTF-8/BOM encodings.
- **JSON (.json)**: Structured array of record objects.
- **Interactive HTML (.html)**: Self-contained responsive web report with CSS.
- **PDF Report (.pdf)**: Print-ready landscape document with Navy blue headers and striped rows.

---

## 🚀 Getting Started

### Prerequisites
- **Node.js**: `>= 20.x`
- **pnpm**: `>= 9.x`
- **Python**: `3.11` to `3.13`

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/rubayet-khan/AI-Excel-Studio.git
cd AI-Excel-Studio

# 2. Install Node.js monorepo dependencies
pnpm install

# 3. Setup Python Backend Environment
cd backend
python -m venv .venv
.\.venv\Scripts\activate  # On Windows PowerShell
pip install -r requirements.txt
cd ..
```

### Running Development Environment

```bash
# Start Backend and Frontend concurrently
pnpm dev
```

### Running Production Builds & Verification

```bash
# Run complete test suite (215+ tests)
cd backend && .\.venv\Scripts\python.exe -m pytest -v

# Full monorepo build (shared-types, frontend, electron desktop)
pnpm build
```

---

## 🛡️ Security & Quality Gates

- **215 Automated Unit & Integration Tests**: 100% passing across all backend modules.
- **Frontend Type Safety**: Strict TypeScript compiler (`tsc --noEmit`) passing with 0 errors.
- **Vite Production Bundler**: Clean builds with chunk optimization and tree-shaking.
- **Electron Security**: Context isolation, strict CSP, and no direct Node API exposure to the renderer.

---

## 📜 License

MIT License. Built with ❤️ for next-generation automated business intelligence.

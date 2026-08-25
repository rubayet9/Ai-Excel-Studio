# AI Excel Studio

**"Tell it what you need. It builds the spreadsheet."**

AI Excel Studio is an AI-native spreadsheet automation desktop application for Windows. It uses Google Gemini to understand natural-language commands and executes them using deterministic spreadsheet tools.

---

## Features

### Core
- 🤖 **AI Command Engine** — Type what you need in natural language, the AI creates an execution plan
- 📊 **Visual Spreadsheet Editor** — Full-featured grid with formulas, formatting, filters, freeze panes
- 📁 **Excel Operations** — Create, open, edit, sort, filter, deduplicate, normalize, format workbooks
- 🔄 **Multi-step Automation** — Chain complex operations in a single prompt

### Import / Export
- 📄 **PDF → Excel** — Extract tables from digital and scanned PDFs
- 🖼️ **Image → Excel** — OCR-powered table extraction from JPG/PNG
- 📤 **Excel → PDF/PNG/JPG** — Professional export with watermarks, logos, page setup
- 📥 **Import** — XLSX, XLS, CSV, TSV and more

### Professional Output
- 🎨 **Professional Reports** — Styled headers, alternating rows, borders, number formats
- 💧 **Watermark System** — Text and image watermarks with full positioning control
- 🏢 **Branding** — Company logo, headers, footers, page numbering
- 🖨️ **Print-Ready** — Page setup, margins, repeat rows, fit-to-width

### Data Intelligence
- 🔍 **Duplicate Detection** — Exact, normalized, and fuzzy duplicate finding
- 📞 **Phone Normalization** — Bangladesh phone number format standardization
- 🧹 **Data Cleaning** — Whitespace, nulls, dates, emails, currency normalization
- 📊 **Summaries & Charts** — AI-generated pivot-style summaries and charts

### Integrations
- 🗺️ **Google Places API** — Official API search (not scraping) for business data
- 🧠 **Gemini AI** — Primary AI provider with structured tool calling
- 🔌 **Provider Abstraction** — Future support for OpenAI and local LLMs

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Desktop Shell | Electron |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic, Uvicorn |
| Database | SQLite, SQLAlchemy, Alembic |
| Excel Engine | openpyxl, XlsxWriter, pandas |
| PDF | PyMuPDF, pdfplumber |
| OCR | PaddleOCR (default), Tesseract (optional) |
| AI | Google Gemini (primary), OpenAI (future) |

---

## Requirements

- **OS**: Windows 10/11
- **Node.js**: >= 20.x
- **Python**: >= 3.11
- **pnpm**: >= 9.x

### Optional
- LibreOffice (headless PDF conversion)
- Tesseract OCR (alternative OCR engine)

---

## Quick Start

### 1. Clone & Install

```bash
git clone <repo-url>
cd ai-excel-studio
pnpm install
```

### 2. Python Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Environment

```bash
copy .env.example .env
# Edit .env with your API keys
```

### 4. Development

```bash
# Start everything
pnpm dev

# Or individually:
pnpm dev:backend    # FastAPI on localhost:8000
pnpm dev:frontend   # Vite on localhost:5173
pnpm dev:desktop    # Electron window
```

### 5. Build Desktop App

```bash
pnpm package
# Output: release/AI-Excel-Studio-Setup.exe
```

---

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `APP_ENV` | `development` / `production` | No |
| `GEMINI_API_KEY` | Google Gemini API key | For AI features |
| `GOOGLE_MAPS_API_KEY` | Google Places API key | For Places search |
| `OPENAI_API_KEY` | OpenAI API key | Future |
| `LOG_LEVEL` | Logging level | No |
| `MAX_UPLOAD_MB` | Max upload size in MB | No |

---

## Testing

```bash
# Backend tests
cd backend && pytest

# Frontend type check
pnpm typecheck

# Lint
pnpm lint
```

---

## Project Structure

```
ai-excel-studio/
├── apps/
│   ├── desktop/          # Electron shell
│   └── frontend/         # React + Vite UI
├── backend/              # Python FastAPI
├── packages/
│   └── shared-types/     # Shared TypeScript types
├── docs/                 # Documentation
├── assets/               # Icons, templates, samples
├── migrations/           # Database migrations
└── scripts/              # Dev, build, test scripts
```

---

## Known Limitations (Initial Build)

- Windows-first (macOS/Linux packaging not yet configured)
- Single local user (no multi-user auth)
- Gemini-only AI (OpenAI/local LLM coming later)
- No real-time collaboration
- Chart support limited to basic types

---

## License

MIT — see [LICENSE](./LICENSE)

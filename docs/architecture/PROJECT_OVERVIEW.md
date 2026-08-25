# AI Excel Studio — Project Overview

## What Is AI Excel Studio?

AI Excel Studio is an AI-native spreadsheet automation desktop application for Windows. Users type natural-language commands, and the application creates, edits, transforms, and exports professional Excel workbooks using deterministic tools orchestrated by AI.

## Architecture

```
USER PROMPT
     ↓
AI COMMAND INTERPRETER (Gemini)
     ↓
STRUCTURED EXECUTION PLAN
     ↓
TOOL / AGENT ORCHESTRATOR
     ↓
DETERMINISTIC SERVICES
├── Excel Service
├── Data Cleaning Service
├── PDF Service
├── OCR Service
├── Image Service
├── Places Service
├── Export Service
└── QA / Validation Service
     ↓
OUTPUT ARTIFACTS
     ↓
AUTOMATED QA
     ↓
FINAL RESULT
```

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Desktop Shell | Electron |
| Frontend | React + TypeScript + Vite + Tailwind CSS |
| Backend | Python + FastAPI + Pydantic + Uvicorn |
| Database | SQLite + SQLAlchemy + Alembic |
| Excel | openpyxl + XlsxWriter + pandas |
| PDF | PyMuPDF + pdfplumber |
| OCR | PaddleOCR / Tesseract |
| AI | Google Gemini (primary) |
| Places | Google Places API (New) |
| Packaging | Electron Builder |

## Key Principles

1. **AI plans, tools execute.** AI produces structured commands. Deterministic code performs the actual operations.
2. **Never silently modify source files.** Preserve originals, create copies, show changes.
3. **Every artifact is traceable.** Operation ID, source, timestamp, status, output.
4. **Deterministic operations stay deterministic.** Sort, filter, deduplicate — code handles these, not AI.
5. **Treat AI output as untrusted.** Validate through tool registry before execution.

## Application Layout

```
┌─────────────────────────────────────────────────────────┐
│ TOP BAR                                                 │
│ Logo | Project | Undo | Redo | Save | Export | Profile  │
├──────────────┬──────────────────────────────────────────┤
│ SIDEBAR      │ MAIN WORKSPACE                           │
│              │                                          │
│ Dashboard    │                                          │
│ AI Command   │                                          │
│ Spreadsheet  │                                          │
│ Import       │                                          │
│ Places       │                                          │
│ Templates    │                                          │
│ History      │                                          │
│ Settings     │                                          │
├──────────────┴──────────────────────────────────────────┤
│ STATUS BAR                                              │
│ Job status | Rows | Sheets | File | AI | Sync           │
└─────────────────────────────────────────────────────────┘
```

## Development Phases

| Phase | Description | Status |
|-------|-------------|--------|
| 0 | Repository + Docs | ✅ |
| 1 | Scaffold (Electron + React + FastAPI) | 🔄 |
| 2 | Database Models | ⬜ |
| 3 | File Management | ⬜ |
| 4 | Excel Engine | ⬜ |
| 5 | Spreadsheet UI | ⬜ |
| 6 | AI Command Engine | ⬜ |
| 7 | PDF / OCR | ⬜ |
| 8 | Exports | ⬜ |
| 9 | Google Places | ⬜ |
| 10 | QA / Repair | ⬜ |
| 11 | UI Polish | ⬜ |
| 12 | Packaging | ⬜ |

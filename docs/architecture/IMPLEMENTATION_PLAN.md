# AI Excel Studio — Implementation Plan (Architecture Doc)

This document tracks the implementation phases and serves as the living architecture reference.

## Current Phase: 6 — AI Command Engine

### Completed
- [x] Phase 0: Environment inspection, git init, config files, docs
- [x] Phase 1: Monorepo (pnpm), FastAPI backend, Electron shell, React frontend, shared types
- [x] Phase 2: Database models, repositories, Alembic migration
- [x] Phase 3: File management, path security, REST API
- [x] Phase 4: Excel Engine (openpyxl, pandas, tool registry, 24 tools, 105 tests)
- [x] Phase 5: Spreadsheet UI (interactive data grid, formula bar, toolbar, sheet tabs, modals)

### Next Up
- [ ] Phase 6: AI Command Engine (Gemini orchestration, planning, tool dispatch)

## Environment

| Component | Version |
|-----------|---------|
| Node.js | v24.17.0 |
| Python | 3.13.14 |
| npm | 11.13.0 |
| pnpm | latest |
| Git | 2.55.0 |
| OS | Windows 10 (19045) |
| LibreOffice | Not installed (optional) |
| Tesseract | Not installed (optional) |

## Architecture Decisions

### ADR-001: Monorepo with pnpm
- Single repository for Electron, React, Python backend, shared types
- pnpm workspaces for JavaScript packages
- pyproject.toml for Python

### ADR-002: Hybrid Desktop Architecture
- Electron main process manages window + Python subprocess
- React frontend served via Vite dev server (dev) or bundled (prod)
- FastAPI backend runs as child process, communicates via HTTP/WebSocket
- Secure IPC bridge for Electron-specific operations (file dialogs, OS integration)

### ADR-003: SQLite First
- SQLite for initial desktop MVP
- SQLAlchemy ORM with Alembic migrations
- Repository pattern abstracts DB access for future PostgreSQL support

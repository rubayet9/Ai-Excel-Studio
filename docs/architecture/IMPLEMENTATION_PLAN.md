# AI Excel Studio — Implementation Plan (Architecture Doc)

This document tracks the implementation phases and serves as the living architecture reference.

## Current Phase: 1 — Scaffold

### Completed
- [x] Phase 0: Environment inspection
- [x] Phase 0: Git repository initialized
- [x] Phase 0: Configuration files (.gitignore, .editorconfig, .env.example)
- [x] Phase 0: Architecture documentation

### In Progress
- [ ] Phase 1: Monorepo setup (pnpm workspace)
- [ ] Phase 1: Python FastAPI backend scaffold
- [ ] Phase 1: Electron desktop shell
- [ ] Phase 1: React frontend scaffold
- [ ] Phase 1: Shared types package
- [ ] Phase 1: Development scripts
- [ ] Phase 1: Verification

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

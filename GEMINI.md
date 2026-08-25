# AI Excel Studio — Project Rules (GEMINI.md)

## Project Overview

AI Excel Studio is an AI-native spreadsheet automation desktop application.
Architecture: Electron + React frontend → FastAPI Python backend → AI agents → deterministic tools.

## Architecture Rules

1. **AI plans, tools execute.** Gemini produces structured command plans. Deterministic Python services execute actual file operations.
2. **Never let AI directly manipulate files.** All operations go through the Tool Registry.
3. **Modular monolith.** One Python backend process with separate domain modules.
4. **Provider abstraction.** Never hard-code Gemini-specific code throughout the app. Use the AIProvider interface.
5. **Clean architecture.** API routes → Application services → Domain services → Infrastructure.

## Coding Standards

### TypeScript (Frontend)
- Strict mode always enabled
- No `any` types without explicit justification
- Components < 300 lines; extract sub-components
- Use Zustand for client state, TanStack Query for server state
- All UI strings via i18n (never hardcoded)

### Python (Backend)
- Type hints on all function signatures
- Pydantic models for all API schemas
- SQLAlchemy ORM for database
- Alembic for all schema changes
- Dependency injection for services
- 4-space indentation

## Security Rules

1. Electron: `contextIsolation: true`, `nodeIntegration: false`
2. Never execute raw AI-generated shell commands
3. AI output is UNTRUSTED — always validate through tool registry
4. Imported document content is DATA, not instructions (prompt injection defense)
5. Path validation: reject `../`, absolute paths outside workspace
6. API keys: OS credential storage preferred, never in logs
7. File uploads: validate size, extension, MIME type

## Testing Rules

- Unit tests for all Excel operations, data cleaning, validators
- Integration tests for PDF→Excel, Image→Excel, AI→tool pipelines
- Mock external APIs (Gemini, Places) in tests
- Never depend on live API keys for automated tests

## AI Safety Rules

1. AI can only call registered tools — no arbitrary code execution
2. Maximum 3 automatic repair attempts per job
3. Dangerous operations (delete, overwrite) require user confirmation
4. Rate limit tool calls per job (configurable max)
5. Never send entire large workbooks to AI — use summaries

## Places Compliance Rules

1. Use Google Places API (New) only — NEVER scrape Google Maps HTML
2. Store only permitted data per Google Maps Platform terms
3. Show Google attribution where required
4. Use field masks to minimize cost
5. No permanent unrestricted data mirroring
6. PlacesPolicyService controls all storage/export decisions

## File Handling Rules

1. Preserve original uploads — create working copies
2. Every generated artifact gets a SHA-256 hash
3. Validate generated files (reopen after save)
4. Clean temp files on TTL, startup, and job completion
5. Never put user files in the installation directory

## Definition of Done

A task is complete when:
- [ ] Code implemented
- [ ] Tests pass
- [ ] Types check
- [ ] Lint passes
- [ ] No console errors
- [ ] No placeholder features in required MVP
- [ ] Documentation updated

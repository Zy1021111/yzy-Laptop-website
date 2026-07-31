# FastAPI API Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a minimal, testable FastAPI foundation under `apps/api` that establishes configuration, health checks, request IDs, unified errors, versioned routing, and mock-backed laptop/brand contracts.

**Architecture:** Keep HTTP routing thin, place response/request contracts in schemas, and expose repository/queue protocols so mock adapters can run before PostgreSQL and Redis branches merge. Database migrations remain outside the API worktree.

**Tech Stack:** Python 3.14, FastAPI, Pydantic v2, pydantic-settings, pytest, pytest-asyncio, httpx, Ruff, mypy.

## Global Constraints

- API code lives in `apps/api` inside the `api-fastapi` worktree.
- Production code is written only after a focused failing test.
- `page_size` defaults to 24 and is capped at 100.
- All errors use the `{error: {code, message, details, request_id}}` envelope.
- `/health` is process-only; `/ready` checks required adapters.
- Admin credentials are server-side only and are never logged.

### Task 1: Project metadata and importable application

**Files:**
- Create: `apps/api/pyproject.toml`
- Create: `apps/api/app/__init__.py`
- Create: `apps/api/tests/test_import.py`

- [x] Write a failing import test.
- [x] Run the focused test and verify it fails because `app.main` is absent.
- [x] Add the minimal project metadata and package marker.
- [x] Run the focused test and verify it passes.

### Task 2: Configuration and application factory

**Files:**
- Create: `apps/api/app/core/config.py`
- Create: `apps/api/app/main.py`
- Create: `apps/api/tests/test_config.py`

- [x] Test default pagination and environment-based settings.
- [x] Verify the test fails before implementation.
- [x] Implement `Settings` with bounded pagination and `create_app()`.
- [x] Verify focused tests pass.

### Task 3: Health endpoints and request IDs

**Files:**
- Create: `apps/api/app/core/middleware.py`
- Create: `apps/api/app/api/router.py`
- Create: `apps/api/tests/test_health.py`

- [x] Test `/health`, `/ready`, and response `X-Request-ID`.
- [x] Verify the tests fail before implementation.
- [x] Implement process health, adapter-neutral readiness, and request ID middleware.
- [x] Verify focused tests pass.

### Task 4: Unified error responses and common schemas

**Files:**
- Create: `apps/api/app/schemas/common.py`
- Create: `apps/api/app/schemas/error.py`
- Create: `apps/api/app/core/exceptions.py`
- Create: `apps/api/app/core/error_handlers.py`
- Create: `apps/api/tests/test_errors.py`

- [x] Test a domain exception and validation error against the agreed envelope.
- [x] Verify the tests fail before implementation.
- [x] Implement the envelope and exception handlers.
- [x] Verify focused tests pass.

### Task 5: Mock-backed public contracts

**Files:**
- Create: `apps/api/app/schemas/laptop.py`
- Create: `apps/api/app/schemas/brand.py`
- Create: `apps/api/app/repositories/protocols.py`
- Create: `apps/api/app/mocks/repositories.py`
- Create: `apps/api/app/api/v1/router.py`
- Create: `apps/api/app/api/v1/laptops.py`
- Create: `apps/api/app/api/v1/brands.py`
- Create: `apps/api/tests/contract/test_public_api.py`

- [x] Test list, detail, brands, and not-found response contracts.
- [x] Verify tests fail before implementation.
- [x] Implement the smallest mock repository and thin routers.
- [x] Verify contract tests pass.

### Task 6: Quality gates and documentation

**Files:**
- Create: `apps/api/.env.example`
- Create: `apps/api/README.md`
- Modify: `apps/api/pyproject.toml`

- [x] Add pytest, Ruff, and mypy configuration.
- [x] Run the full test suite, Ruff, mypy, and OpenAPI import checks.
- [x] Document local startup and adapter boundaries.
- [x] Re-run all checks and inspect `git diff --check`.

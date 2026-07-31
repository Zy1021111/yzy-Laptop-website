# Laptop Platform API

FastAPI service for the laptop catalog. The first phase runs with a mock catalog repository; PostgreSQL and Redis adapters can be added behind the existing protocols without changing routers.

## Run locally

```powershell
python -m pip install -e ".[dev]"
python -m uvicorn app.main:app --reload --port 8000
```

Endpoints:

```text
GET /health
GET /ready
GET /api/v1/laptops
GET /api/v1/laptops/{slug}
GET /api/v1/brands
```

The admin credential is server-side only. It must not be exposed to browser bundles.

## Checks

```powershell
python -m pytest -q
ruff check .
mypy app
```

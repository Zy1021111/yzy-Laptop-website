FROM python:3.14-slim
WORKDIR /app
COPY apps/api/pyproject.toml ./
COPY apps/api/app ./app
COPY infra/postgres ./infra/postgres
RUN pip install --no-cache-dir . "uvicorn[standard]>=0.34,<1.0" "alembic>=1.15,<2.0" "sqlalchemy>=2.0,<3.0" "psycopg[binary]>=3.2,<4.0"
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

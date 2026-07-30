FROM python:3.14-slim
WORKDIR /app
COPY pyproject.toml ./
COPY app ./app
COPY tests ./tests
RUN pip install --no-cache-dir . "uvicorn[standard]>=0.34,<1.0"
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

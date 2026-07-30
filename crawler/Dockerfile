FROM python:3.14-slim
WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY crawler ./crawler
RUN pip install --no-cache-dir .
ENV PYTHONUNBUFFERED=1

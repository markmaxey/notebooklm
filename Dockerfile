# Multi-stage production Dockerfile for NotebookBridge
FROM ghcr.io/astral-sh/uv:python3.11-bookworm-slim AS builder

WORKDIR /app

# Enable bytecode compilation
ENV UV_COMPILE_BYTECODE=1

# Copy project definition and lock file
COPY pyproject.toml uv.lock ./
COPY src/ ./src/

# Install dependencies into virtual environment
RUN uv sync --frozen --no-dev

# Production runtime stage
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies required by Playwright and Tesseract OCR
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    libglib2.0-0 \
    libnss3 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libpango-1.0-0 \
    libcairo2 \
    libasound2 \
    && rm -rf /var/lib/apt/lists/*

# Copy virtual environment and source package from builder
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/src /app/src

# Set environment path to use app virtual environment
ENV PATH="/app/.venv/bin:$PATH"

# Create non-root user for security
RUN useradd -m -u 1000 notebookuser && chown -R notebookuser:notebookuser /app
USER notebookuser

ENTRYPOINT ["notebookbridge"]
CMD ["--help"]

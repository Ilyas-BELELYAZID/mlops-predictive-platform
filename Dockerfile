# ==========================================
# Stage 1: Builder (Install runtime deps)
# ==========================================
FROM python:3.13-slim AS builder

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ==========================================
# Stage 2: Runtime (Lean, non-root image)
# ==========================================
FROM python:3.13-slim AS runtime

ARG MODEL_VERSION=1.0.0

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    MODEL_VERSION=${MODEL_VERSION}

WORKDIR /app

# Create a non-root system user for container security
RUN groupadd --system appgroup && \
    useradd --system --gid appgroup --create-home appuser

# Copy pre-built virtualenv from builder
COPY --from=builder /opt/venv /opt/venv

# Copy application code, config, and trained model artifacts
COPY --chown=appuser:appgroup app/ ./app/
COPY --chown=appuser:appgroup src/ ./src/
COPY --chown=appuser:appgroup models/ ./models/

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

# ==============================================================================
# Automated M.Tech & Ph.D. Lab Timetable Allocation & Management System
# Backend Production Dockerfile (FastAPI + CP-SAT + SQLAlchemy)
# ==============================================================================

FROM python:3.11-slim AS builder

WORKDIR /app

# Install build essentials if needed for wheels
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy backend package specification
COPY backend/pyproject.toml /app/backend/

# Install dependencies into virtualenv
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -e /app/backend

# ==============================================================================
# Production Runner Stage
# ==============================================================================
FROM python:3.11-slim AS runner

WORKDIR /app

# Install runtime libpq for PostgreSQL connectivity and curl for healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy virtualenv from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
ENV PYTHONPATH="/app"
ENV PYTHONUNBUFFERED=1

# Copy backend application and database migrations
COPY backend /app/backend

# Create non-root system user
RUN useradd -m -u 1001 appuser && \
    chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]


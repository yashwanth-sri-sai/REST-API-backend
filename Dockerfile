# Stage 1: Build dependency layer
FROM python:3.11-slim AS builder

WORKDIR /code

# Install system dependencies required for compilation (if any)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt


# Stage 2: Clean runtime environment
FROM python:3.11-slim

WORKDIR /code

# Create a non-privileged user and group for security hardening
RUN groupadd -r appgroup && useradd -r -g appgroup appuser

# Copy virtualenv from builder stage
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy source code and ensure permissions belong to non-root user
COPY --chown=appuser:appgroup app/ app/

# Switch to execution user
USER appuser

EXPOSE 8000

# Launch server binding to 0.0.0.0 for external network access
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

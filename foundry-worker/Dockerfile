# ==============================================================================
# ExploitReplay - Remote Foundry Execution Worker
# Multi-stage Docker build pinning Foundry v1.9.0
# ==============================================================================

# Stage 1: Pinned Foundry binary extraction
FROM ghcr.io/foundry-rs/foundry:v1.9.0 AS foundry-bin

# Stage 2: Hardened Python Runtime
FROM python:3.11-slim-bookworm

LABEL maintainer="ExploitReplay Security Team"
LABEL description="Isolated EVM Foundry Execution Worker Microservice"
LABEL version="1.0.0"
LABEL foundry.version="v1.9.0"

# Install minimal system dependencies & ca-certificates
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    git \
    libssl3 \
    && rm -rf /var/lib/apt/lists/*

# Copy pinned forge and anvil binaries from foundry-bin
COPY --from=foundry-bin /usr/local/bin/forge /usr/local/bin/forge
COPY --from=foundry-bin /usr/local/bin/anvil /usr/local/bin/anvil

# Ensure binaries have executable permissions
RUN chmod +x /usr/local/bin/forge /usr/local/bin/anvil

# Create non-root unprivileged service user and group
RUN groupadd -g 10001 worker && \
    useradd -u 10001 -g worker -d /home/worker -m -s /bin/bash worker

WORKDIR /app

# Install Python requirements
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY app /app/app

# Set ownership to unprivileged worker user
RUN chown -R worker:worker /app /home/worker

# Switch to unprivileged user
USER worker

# Set environment defaults
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    WORKER_ENV=production \
    WORKER_HOST=0.0.0.0 \
    WORKER_PORT=8001 \
    PATH="/home/worker/.local/bin:/usr/local/bin:$PATH"

# Healthcheck monitoring the health endpoint respecting dynamic PORT
HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:${PORT:-8001}/health || exit 1

EXPOSE 8001

# Run single-worker Uvicorn expanding dynamic Railway $PORT (defaults to 8001 if unset)
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8001} --workers 1"]

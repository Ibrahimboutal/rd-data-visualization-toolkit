# ==========================================
# Stage 1: Build & Dependency Installation
# ==========================================
FROM python:3.12-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install dependencies into a wheels directory to avoid compiling in final image
RUN pip install --no-cache-dir --user -r requirements.txt

# ==========================================
# Stage 2: Minimal Runtime Environment
# ==========================================
FROM python:3.12-slim AS runner

WORKDIR /app

# Create a non-privileged system user for security compliance
RUN groupadd -g 999 appuser && \
    useradd -r -u 999 -g appuser -s /sbin/nologin appuser

# Copy installed packages from builder stage
COPY --from=builder /root/.local /home/appuser/.local
COPY --from=builder /app /app

# Ensure local bin is on PATH for the appuser
ENV PATH=/home/appuser/.local/bin:$PATH
ENV PYTHONUNBUFFERED=1

# Copy project files
COPY config.py .
COPY main.py .
COPY src/ ./src/
COPY static/ ./static/
COPY sample_data/ ./sample_data/

# Secure directory ownership
RUN chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

# Run FastAPI app with Uvicorn
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM python:3.10-slim

WORKDIR /app

# Configure single-thread execution & container-safe paths (recommended >= 2 GB RAM on Azure)
ENV TF_CPP_MIN_LOG_LEVEL="3" \
    CUDA_VISIBLE_DEVICES="-1" \
    TF_ENABLE_ONEDNN_OPTS="0" \
    OMP_NUM_THREADS="1" \
    MKL_NUM_THREADS="1" \
    OPENBLAS_NUM_THREADS="1" \
    VECLIB_MAXIMUM_THREADS="1" \
    NUMEXPR_NUM_THREADS="1" \
    YOLO_CONFIG_DIR="/tmp" \
    PYTHONUNBUFFERED="1"

# Install system dependencies for OpenCV and networking
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Upgrade pip to avoid wheel metadata mismatch bugs
RUN pip install --no-cache-dir --upgrade pip

# Install PyTorch CPU using --extra-index-url so PyPI dependencies resolve cleanly
RUN pip install --no-cache-dir torch torchvision --extra-index-url https://download.pytorch.org/whl/cpu

# Copy requirements and install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code, models, and sample CCTV assets
COPY . .

# Ensure writable data directory exists for SQLite alert dispatches
RUN mkdir -p /app/data

# Expose port (Azure Container Apps / App Service / Render sets PORT)
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD sh -c "curl -fsS http://127.0.0.1:${PORT:-8000}/api/health || exit 1"

# Start FastAPI server with 1 worker so PyTorch + TF + YOLO stay comfortably within container RAM
CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]

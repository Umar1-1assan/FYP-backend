# Use official Python runtime as base image
FROM python:3.10

# Set working directory
WORKDIR /app

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

# Install system dependencies for OpenCV
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libglib2.0-0 \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (for better caching)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copy model files
COPY DenseNet5d256New.h5 .
COPY leaf_detect.h5 .

# Copy application code
COPY app.py .
COPY DLModelfunctions.py .
COPY auth/ ./auth/
COPY leafscan/ ./leafscan/
COPY plants/ ./plants/
COPY s3_utils.py .

# Create directories for uploads and storage
RUN mkdir -p /app/uploads /app/storage

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:5000/', timeout=5)"

# Run the application
CMD ["python", "app.py"]

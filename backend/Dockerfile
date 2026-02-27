FROM python:3.11-slim

WORKDIR /app

# Set BUILD_VERSION as environment variable
ARG BUILD_VERSION
ENV BUILD_VERSION=${BUILD_VERSION}

# Copy requirements and install Python dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend application code
COPY backend/ .

# Default command (can be overridden in docker-compose)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

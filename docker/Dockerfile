# Use official Python slim image — smaller than full Python image
# slim = no extra OS tools, just what Python needs to run
FROM python:3.11-slim

# Set working directory inside the container
WORKDIR /app

# Copy requirements first — Docker caches this layer
# If requirements.txt hasn't changed, Docker skips reinstalling packages
# This makes rebuilds much faster during development
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY src/ ./src/
COPY config/ ./config/

# The port the app listens on inside the container
EXPOSE 8000

# Health check — Docker checks this to know if the container is healthy
# Checks every 30s, times out after 10s, retries 3 times before marking unhealthy
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Command to start the app
CMD ["python", "-m", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]

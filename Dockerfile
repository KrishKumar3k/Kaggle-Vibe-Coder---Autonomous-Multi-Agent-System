FROM python:3.11-slim

WORKDIR /app

# Install Kaggle CLI
RUN pip install --no-cache-dir kaggle

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create directories
RUN mkdir -p models data logs /root/.kaggle

# Expose FastAPI Dashboard port
EXPOSE 8000

# Run the application (starts dashboard server by default)
CMD ["python", "main.py", "--host", "0.0.0.0", "--port", "8000"]

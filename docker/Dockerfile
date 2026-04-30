FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app

# Install system dependencies (including WeasyPrint runtime libs)
RUN apt-get update && apt-get install -y \
    postgresql-client \
    gcc \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libcairo2 \
    libcairo-gobject2 \
    libgdk-pixbuf-2.0-0 \
    libffi-dev \
    libglib2.0-0 \
    libharfbuzz0b \
    libpangoft2-1.0-0 \
    libfontconfig1 \
    fonts-liberation \
    libjpeg-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements/base.txt requirements/base.txt

# Install Python dependencies
RUN pip install --upgrade pip setuptools wheel && \
    pip install -r requirements/base.txt

# Copy project
COPY . .

# Create directories for uploads and static files
RUN mkdir -p /app/media /app/static

EXPOSE 8000

CMD ["gunicorn", "mcms.config.wsgi:application", "--bind", "0.0.0.0:8000"]

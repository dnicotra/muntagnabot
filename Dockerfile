# Use Python 3.13 slim base image with multi-architecture support
FROM python:3.13-slim

# Set working directory
WORKDIR /app

# Install system dependencies including build tools for ARM compilation
RUN apt-get update && apt-get install -y \
    curl \
    build-essential \
    libssl-dev \
    libffi-dev \
    python3-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Install uv
RUN pip install uv

# Copy project files
COPY pyproject.toml uv.lock ./
COPY . .

# Install dependencies using uv
RUN uv sync --frozen

# Create data and output directories
RUN mkdir -p data output

# Copy environment template (actual .env should be mounted or provided at runtime)
COPY .env.template .env.template

# Set the default command
CMD ["uv", "run", "main.py"]

FROM python:3.11-slim as base

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

# Set working directory
WORKDIR /app

# Copy dependency files
COPY pyproject.toml ./

# Development stage
FROM base as development
RUN uv sync --all-extras
COPY . .
EXPOSE 8000
CMD ["uvicorn", "bondfoundry.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# Production stage
FROM base as production
RUN uv sync --no-dev
COPY src/ ./src/
EXPOSE 8000
CMD ["uvicorn", "bondfoundry.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM python:3.10.11-slim

WORKDIR /app

# Copy package metadata and the dependency lockfile
COPY pyproject.toml README.md requirements-lock.txt ./

# Copy application source
COPY src ./src

# Install exact locked dependencies, then install AEGIS
RUN python -m pip install --no-cache-dir -r requirements-lock.txt 
    && python -m pip install --no-cache-dir --no-deps .

ENV PYTHONDONTWRITEBYTECODE=1

CMD ["python", "-m", "aegis"]

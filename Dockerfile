FROM python:3.10.11-slim

WORKDIR /app

COPY pyproject.toml README.md requirements-lock.txt ./
COPY src ./src

RUN python -m pip install --no-cache-dir -r requirements-lock.txt && python -m pip install --no-cache-dir --no-deps .

ENV PYTHONDONTWRITEBYTECODE=1

CMD ["python", "-m", "aegis"]

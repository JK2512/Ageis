
FROM python:3.10.11-slim

WORKDIR /app

COPY pyproject.toml .
COPY src ./src
COPY tests ./tests

RUN python -m pip install --no-cache-dir .

ENV PYTHONDONTWRITEBYTECODE=1

CMD ["python", "-m", "aegis"]

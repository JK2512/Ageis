FROM python:3.13.5-slim
WORKDIR /app
COPY src ./src
COPY tests ./tests
ENV PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1
CMD ["python", "-m", "aegis"]

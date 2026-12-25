FROM python:3.13-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 FASTEMBED_CACHE_PATH=/app/models

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini ./
COPY migrations migrations
COPY app app
RUN useradd --create-home app && mkdir models && chown app models
USER app
# The model is part of the image, so a fresh server does not have to download it.
RUN python -c "from app.matching.semantic import load_model; load_model()"

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

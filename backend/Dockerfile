FROM python:3.13-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 FASTEMBED_CACHE_PATH=/app/models

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini serve.py ./
COPY migrations migrations
COPY app app
RUN useradd --create-home app && mkdir models && chown app models
USER app
# The model is part of the image, so a fresh server does not have to download it.
RUN python -c "from app.matching.semantic import load_model; load_model()"

# Free hosting has no separate release step, so this runs "alembic upgrade head" before serving.
CMD ["python", "serve.py"]

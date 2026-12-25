# docker build -t resume-spike . ; docker run --rm --memory=512m --memory-swap=512m --cpus=0.1 resume-spike
FROM python:3.13-slim
WORKDIR /spike
ENV FASTEMBED_CACHE_PATH=/spike/models
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY embeddings.py .
RUN python embeddings.py --download-only
CMD ["python", "embeddings.py"]

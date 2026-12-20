FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8000 OMP_THREAD_LIMIT=1
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt
RUN useradd --create-home --uid 10001 converter
COPY --chown=converter:converter app ./app
COPY --chown=converter:converter web.py server.py web_worker.py ./
COPY --chown=converter:converter templates ./templates
COPY --chown=converter:converter static ./static
USER converter
EXPOSE 8000
CMD ["python", "server.py"]

FROM python:3.11-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt
COPY src/ src/
COPY data/ data/
RUN mkdir -p models \
    && PYTHONPATH=/install/lib/python3.11/site-packages python data/generate_seed.py \
    && PYTHONPATH=/install/lib/python3.11/site-packages:/build python -m src.models.train

FROM python:3.11-slim
WORKDIR /app
COPY --from=builder /install /usr/local
COPY src/ src/
COPY --from=builder /build/models models/
COPY --from=builder /build/data data/
RUN useradd --create-home --uid 10001 appuser && chown -R appuser /app
USER appuser
ENV PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=2)" || exit 1
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
